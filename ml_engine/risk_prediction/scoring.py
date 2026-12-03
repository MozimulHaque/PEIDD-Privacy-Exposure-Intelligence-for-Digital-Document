"""Transparent, configurable 0-100 exposure score.
NOT a calibrated re-identification probability. Thresholds are initial, configurable defaults.
"""
from collections import Counter

WEIGHTS = {"direct": 18, "quasi": 7}
COMBO_BONUS = 15
THRESHOLDS = [(25, "Low"), (50, "Moderate"), (75, "High"), (100, "Critical")]


def features(entities: list[dict], combos: list[dict]) -> dict:
    c = Counter(e["sensitivity"] for e in entities)
    return {"pii_count": len(entities), "direct_identifier_count": c["direct"],
            "quasi_identifier_count": c["quasi"], "identifying_combinations": len(combos),
            "direct_identifier_present": int(c["direct"] > 0)}


def score(entities: list[dict], combos: list[dict]) -> dict:
    f = features(entities, combos)
    contrib = {
        "direct_identifiers": min(f["direct_identifier_count"] * WEIGHTS["direct"], 55),
        "quasi_identifiers": min(f["quasi_identifier_count"] * WEIGHTS["quasi"], 25),
        "identifying_combinations": min(f["identifying_combinations"] * COMBO_BONUS, 30),
    }
    total = min(100, sum(contrib.values()))
    level = next(name for limit, name in THRESHOLDS if total <= limit)
    reasons = []
    if f["direct_identifier_count"]:
        reasons.append(f'{f["direct_identifier_count"]} direct identifier(s) detected')
    if f["quasi_identifier_count"]:
        reasons.append(f'{f["quasi_identifier_count"]} quasi-identifier(s) detected')
    if f["identifying_combinations"]:
        reasons.append(f'{f["identifying_combinations"]} potentially identifying combination(s)')
    explanation = f"{level} privacy exposure: " + "; ".join(reasons) + "." if reasons else "No PII detected."
    return {"score": total, "level": level, "breakdown": contrib, "features": f,
            "explanation": explanation,
            "disclaimer": "Heuristic exposure score, not a calibrated re-identification probability."}
