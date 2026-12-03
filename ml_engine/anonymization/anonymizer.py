"""Anonymizer: per-category transformations by level (basic/standard/strict).
Pseudonymization is NOT irreversible anonymization; the mapping is returned separately and
must be stored encrypted + access-controlled by the caller (never in ordinary logs).
"""
import re

LEVELS = {
    "basic": {"EMAIL", "PHONE", "AADHAAR", "PAN"},
    "standard": {"EMAIL", "PHONE", "AADHAAR", "PAN", "PERSON", "STUDENT_ID", "DOB"},
    "strict": {"EMAIL", "PHONE", "AADHAAR", "PAN", "PERSON", "STUDENT_ID", "DOB",
               "CLASSROOM", "SEAT_ROW", "SEAT_COL", "DEPARTMENT", "LOCATION"},
}


def _mask_phone(t):
    d = re.sub(r"\D", "", t)
    return d[:2] + "X" * (len(d) - 2) if len(d) > 2 else "X" * len(d)


def anonymize(
    text: str,
    entities: list[dict],
    level: str = "standard",
    categories_to_anonymize: set[str] | None = None,
) -> dict:
    if level not in LEVELS:
        raise ValueError("level must be basic, standard or strict")
    active = LEVELS[level] | (categories_to_anonymize or set())
    counters: dict[str, int] = {}
    mapping: dict[str, str] = {}
    out, last = [], 0
    for e in sorted(entities, key=lambda x: x["start"]):
        if e["category"] not in active or e["start"] < last:
            continue
        cat, orig = e["category"], e["text"]
        if cat == "PHONE":
            rep = _mask_phone(orig)
        elif cat in ("PERSON", "STUDENT_ID"):
            if (cat, orig) not in mapping:
                counters[cat] = counters.get(cat, 0) + 1
                mapping[(cat, orig)] = f"[{cat}_{counters[cat]:03d}]"
            rep = mapping[(cat, orig)]
        elif cat == "DOB":
            rep = "[DOB_REDACTED]"
        elif cat in ("CLASSROOM", "DEPARTMENT", "LOCATION"):
            rep = f"[GENERALIZED_{cat}]"
        elif cat in ("SEAT_ROW", "SEAT_COL"):
            rep = "[LOCATION_REDACTED]"
        else:
            rep = f"[{cat}_REDACTED]"
        out.append(text[last:e["start"]]); out.append(rep); last = e["end"]
    out.append(text[last:])
    return {"text": "".join(out), "level": level,
            "reidentification_map": {rep: orig for (_, orig), rep in mapping.items()}}
