"""Hybrid PII detector.

Layer A: regex rules for structured identifiers (always on).
Layer B: label heuristics ("Name: ...") for person names.
Layer C: optional spaCy NER if installed (adds PERSON/ORG/GPE).

Every entity returns: text, category, start, end, method, confidence,
sensitivity, suggested_transformation.
"""
from __future__ import annotations
import re
from dataclasses import dataclass, asdict

# category -> (sensitivity, suggested transformation)
POLICY = {
    "EMAIL": ("direct", "redact"),
    "PHONE": ("direct", "mask"),
    "AADHAAR": ("direct", "redact"),
    "PAN": ("direct", "redact"),
    "STUDENT_ID": ("direct", "tokenize"),
    "DOB": ("direct", "generalize"),
    "PERSON": ("direct", "pseudonymize"),
    "CLASSROOM": ("quasi", "generalize"),
    "SEAT_ROW": ("quasi", "suppress"),
    "SEAT_COL": ("quasi", "suppress"),
    "DEPARTMENT": ("quasi", "generalize"),
    "ORG": ("low", "keep"),
    "LOCATION": ("low", "generalize"),
}

_RULES = [
    ("EMAIL", re.compile(r"\b[\w.+-]+@[\w-]+(?:\.[\w-]+)+\b"), 0.95),
    ("AADHAAR", re.compile(r"\b\d{4}\s?\d{4}\s?\d{4}\b"), 0.80),
    ("PHONE", re.compile(r"(?<!\d)(?:\+91[\s-]?)?[6-9]\d{9}(?!\d)"), 0.90),
    ("PAN", re.compile(r"\b[A-Z]{5}\d{4}[A-Z]\b"), 0.90),
    ("STUDENT_ID", re.compile(r"\b(?:STU|S)[-_]?\d{4,8}\b", re.I), 0.85),
    ("DOB", re.compile(r"\b\d{1,2}[/-]\d{1,2}[/-]\d{2,4}\b"), 0.60),
    ("CLASSROOM", re.compile(r"\b[A-Z]-\d{3}\b"), 0.70),
    ("SEAT_ROW", re.compile(r"\bRow[\s:]*\d{1,2}\b", re.I), 0.80),
    ("SEAT_COL", re.compile(r"\b(?:Column|Col)[\s:]*\d{1,2}\b", re.I), 0.80),
    ("DEPARTMENT", re.compile(r"(?i)\b(?:department|dept)[\s:]+([A-Za-z &]{2,40}?)(?=[,;\n]|$)"), 0.70),
]
_NAME_LABEL = re.compile(r"(?i)\b(?:name|student|teacher)\s*[:\-]\s*([A-Z][a-z]+(?:\s[A-Z][a-z]+){0,2})")


@dataclass
class Entity:
    text: str
    category: str
    start: int
    end: int
    method: str
    confidence: float
    sensitivity: str
    suggested_transformation: str

    def to_dict(self):
        return asdict(self)


def _make(text, cat, s, e, method, conf):
    sens, tr = POLICY.get(cat, ("low", "keep"))
    return Entity(text, cat, s, e, method, conf, sens, tr)


def _spacy_entities(text):
    try:
        import spacy  # optional
        nlp = spacy.load("en_core_web_sm")
    except Exception:
        return []
    out = []
    for ent in nlp(text).ents:
        cat = {"PERSON": "PERSON", "ORG": "ORG", "GPE": "LOCATION", "LOC": "LOCATION"}.get(ent.label_)
        if cat:
            out.append(_make(ent.text, cat, ent.start_char, ent.end_char, "spacy", 0.75))
    return out


def detect(text: str, use_spacy: bool = False) -> list[Entity]:
    found: list[Entity] = []
    for cat, rx, conf in _RULES:
        for m in rx.finditer(text):
            g = 1 if rx.groups else 0
            found.append(_make(m.group(g), cat, m.start(g), m.end(g), "regex", conf))
    for m in _NAME_LABEL.finditer(text):
        found.append(_make(m.group(1), "PERSON", m.start(1), m.end(1), "label-heuristic", 0.80))
    if use_spacy:
        found.extend(_spacy_entities(text))
    found.sort(key=lambda e: (e.start, -e.confidence))
    kept: list[Entity] = []
    for e in found:
        if kept and e.start < kept[-1].end:
            if e.confidence > kept[-1].confidence:
                kept[-1] = e
            continue
        kept.append(e)
    return kept
