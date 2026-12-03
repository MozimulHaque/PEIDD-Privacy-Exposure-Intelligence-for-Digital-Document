import hashlib, io, json
from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, Form
from pydantic import BaseModel, Field, ConfigDict
from sqlalchemy import insert
from ml_engine.pii_detection.detector import detect
from ml_engine.relationship_analyzer.graph import annotate_records, build_graph, identifying_combinations, graph_to_json
from ml_engine.risk_prediction.scoring import score
from ml_engine.anonymization.anonymizer import anonymize
from ml_engine.quasi_identifier.contextual_risk import attributes_from_entities, estimate_contextual_risk
from ..core.config import get_settings
from ..database.schema import documents
from ..services import audit
from .deps import get_conn, require_roles

router = APIRouter(prefix="/api", tags=["analysis"])
ANALYST = require_roles("student", "teacher", "admin")
MAGIC = {".pdf": b"%PDF", ".docx": b"PK\x03\x04"}


class TextIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    text: str = Field(min_length=1, max_length=200_000)
    level: str = Field(default="standard", pattern="^(basic|standard|strict)$")
    population: list[dict[str, str]] = Field(default_factory=list, max_length=5_000)
    target_k: int = Field(default=5, ge=2, le=100)


def full_analysis(
    text: str,
    population: list[dict[str, str]] | None = None,
    target_k: int = 5,
    level: str = "standard",
) -> dict:
    ents = annotate_records(text, [e.to_dict() for e in detect(text)])
    combos = identifying_combinations(ents)
    baseline = anonymize(text, ents, level)
    baseline.pop("reidentification_map")
    result = {
        "entities": ents,
        "combinations": combos,
        "graph": graph_to_json(build_graph(ents)),
        "risk": score(ents, combos),
        "anonymized_preview": baseline,
    }
    if population is not None:
        attributes, ambiguous = attributes_from_entities(ents)
        contextual = estimate_contextual_risk(attributes, population, target_k)
        contextual["ambiguous_categories"] = ambiguous
        contextual["scope_note"] = (
            "Supported quasi-identifiers are combined across the submitted document; "
            "analyze one subject per document for meaningful results."
        )
        result["contextual_risk"] = contextual
        recommendation = contextual.get("recommendation")
        categories = set(recommendation.get("categories_to_transform", [])) if recommendation else set()
        if categories:
            transformed = anonymize(text, ents, level, categories_to_anonymize=categories)
            transformed.pop("reidentification_map")
            result["recommended_transformation"] = {
                "categories": sorted(categories),
                "baseline_level": level,
                "text": transformed["text"],
            }
    return result


def _parse_population_json(value: str) -> list[dict[str, str]]:
    try:
        records = json.loads(value)
    except json.JSONDecodeError as exc:
        raise HTTPException(422, "Reference population must be valid JSON.") from exc
    if not isinstance(records, list) or len(records) > 5_000:
        raise HTTPException(422, "Reference population must be a JSON array of at most 5,000 records.")
    if any(
        not isinstance(record, dict)
        or any(not isinstance(key, str) or not isinstance(item, (str, int, float)) for key, item in record.items())
        for record in records
    ):
        raise HTTPException(422, "Each reference-population record must be an object with string, numeric, or null-free values.")
    return [{key: str(item) for key, item in record.items()} for record in records]


def extract_text(name: str, data: bytes) -> str:
    ext = "." + name.rsplit(".", 1)[-1].lower() if "." in name else ""
    if ext not in (".txt", ".csv", ".pdf", ".docx"):
        raise HTTPException(415, "Unsupported file type")
    if len(data) > get_settings().max_upload_mb * 1024 * 1024:
        raise HTTPException(413, "File too large")
    if ext in MAGIC and not data.startswith(MAGIC[ext]):
        raise HTTPException(415, "File content does not match its extension")
    try:
        if ext in (".txt", ".csv"):
            return data.decode("utf-8", errors="replace")
        if ext == ".docx":
            import docx  # parsed in memory; macros/embedded objects are never executed
            return "\n".join(p.text for p in docx.Document(io.BytesIO(data)).paragraphs)
        import fitz
        with fitz.open(stream=data, filetype="pdf") as pdf:
            return "\n".join(page.get_text() for page in pdf)
    except HTTPException:
        raise
    except Exception:
        raise HTTPException(422, "Could not parse document")


@router.post("/analyze/pii")
def analyze_text(body: TextIn, p=Depends(ANALYST), conn=Depends(get_conn)):
    result = full_analysis(body.text, body.population, body.target_k, body.level)
    audit.log(conn, p.user_id, "analyze_text", "success", f"entities={len(result['entities'])}")
    return result


@router.post("/anonymize")
def anonymize_text(body: TextIn, p=Depends(ANALYST), conn=Depends(get_conn)):
    ents = [e.to_dict() for e in detect(body.text)]
    res = anonymize(body.text, ents, body.level)
    res.pop("reidentification_map")  # never returned to the client by default
    audit.log(conn, p.user_id, "anonymize", "success", body.level)
    return res


@router.post("/documents/upload")
async def upload(
    file: UploadFile = File(...),
    population_json: str = Form(default="[]", max_length=1_000_000),
    target_k: int = Form(default=5, ge=2, le=100),
    level: str = Form(default="standard", pattern="^(basic|standard|strict)$"),
    p=Depends(ANALYST),
    conn=Depends(get_conn),
):
    data = await file.read(get_settings().max_upload_mb * 1024 * 1024 + 1)
    text = extract_text(file.filename or "", data)
    result = full_analysis(text, _parse_population_json(population_json), target_k, level)
    conn.execute(insert(documents).values(owner_id=p.user_id, filename_hash=hashlib.sha256((file.filename or "").encode()).hexdigest(),
                                          risk_score=result["risk"]["score"], risk_level=result["risk"]["level"]))
    audit.log(conn, p.user_id, "document_upload", "success", f"risk={result['risk']['level']}")
    return result  # document text itself is not persisted
