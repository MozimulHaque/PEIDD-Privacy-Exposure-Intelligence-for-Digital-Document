"""Population-relative uniqueness estimates for quasi-identifier combinations."""
from itertools import combinations
import re

QUASI_CATEGORIES = {"CLASSROOM", "SEAT_ROW", "SEAT_COL", "DEPARTMENT"}
TRANSFORMATION_COST = {
    "SEAT_ROW": 1,
    "SEAT_COL": 1,
    "CLASSROOM": 2,
    "DEPARTMENT": 3,
}


def attributes_from_entities(entities: list[dict]) -> tuple[dict[str, str], list[str]]:
    """Return unambiguous quasi-identifier values without exposing them in reports."""
    values: dict[str, set[str]] = {}
    for entity in entities:
        category = entity["category"]
        if category in QUASI_CATEGORIES:
            value = str(entity["text"]).strip()
            if category in {"SEAT_ROW", "SEAT_COL"}:
                number = re.search(r"\d+", value)
                if number:
                    value = number.group()
            values.setdefault(category, set()).add(value)

    attributes = {
        category: next(iter(category_values))
        for category, category_values in values.items()
        if len(category_values) == 1
    }
    ambiguous = sorted(category for category, category_values in values.items() if len(category_values) > 1)
    return attributes, ambiguous


def estimate_contextual_risk(
    attributes: dict[str, str],
    population: list[dict[str, str]],
    target_k: int = 5,
) -> dict:
    """Estimate uniqueness as 100 / matching population rows; this is not a probability."""
    if target_k < 2:
        raise ValueError("target_k must be at least 2")
    if not population:
        return {
            "status": "unavailable",
            "reason": "A reference population is required for a uniqueness estimate.",
            "population_size": 0,
            "matching_records": None,
            "risk_score": None,
            "target_k": target_k,
            "recommendation": None,
        }

    selected = {
        key: str(value).strip().casefold()
        for key, value in attributes.items()
        if key in QUASI_CATEGORIES and str(value).strip()
    }
    if not selected:
        return {
            "status": "unavailable",
            "reason": "No unambiguous supported quasi-identifiers were detected.",
            "population_size": len(population),
            "matching_records": None,
            "risk_score": None,
            "target_k": target_k,
            "recommendation": None,
        }

    def matching_count(fields: set[str]) -> int:
        return sum(
            1
            for record in population
            if all(
                key in record and str(record[key]).strip().casefold() == selected[key]
                for key in fields
            )
        )

    initial_matches = matching_count(set(selected))
    if initial_matches == 0:
        return {
            "status": "no_match",
            "reason": "The combination does not match any reference-population records.",
            "population_size": len(population),
            "matching_records": 0,
            "risk_score": None,
            "target_k": target_k,
            "matched_categories": sorted(selected),
            "recommendation": None,
        }

    initial_risk = round(100 / initial_matches, 2)
    recommendation = None
    if initial_matches >= target_k:
        recommendation = {
            "status": "threshold_met",
            "categories_to_transform": [],
            "matching_records_after": initial_matches,
            "risk_score_after": initial_risk,
            "target_k": target_k,
            "information_loss_cost": 0,
        }
    elif target_k > len(population):
        recommendation = {
            "status": "threshold_unreachable",
            "categories_to_transform": [],
            "matching_records_after": initial_matches,
            "risk_score_after": initial_risk,
            "target_k": target_k,
            "information_loss_cost": None,
        }
    else:
        categories = sorted(selected)
        candidates = []
        for size in range(1, len(categories) + 1):
            for transformed in combinations(categories, size):
                remaining = set(categories) - set(transformed)
                matches = matching_count(remaining)
                if matches >= target_k:
                    cost = sum(TRANSFORMATION_COST.get(category, 2) for category in transformed)
                    candidates.append((cost, size, transformed, matches))

        if candidates:
            cost, _, transformed, matches = min(candidates)
            recommendation = {
                "status": "recommended",
                "categories_to_transform": list(transformed),
                "matching_records_after": matches,
                "risk_score_after": round(100 / matches, 2),
                "target_k": target_k,
                "information_loss_cost": cost,
            }
        else:
            recommendation = {
                "status": "threshold_unreachable",
                "categories_to_transform": [],
                "matching_records_after": initial_matches,
                "risk_score_after": initial_risk,
                "target_k": target_k,
                "information_loss_cost": None,
            }

    return {
        "status": "estimated",
        "population_size": len(population),
        "matching_records": initial_matches,
        "risk_score": initial_risk,
        "target_k": target_k,
        "matched_categories": sorted(selected),
        "recommendation": recommendation,
        "disclaimer": "Population-relative uniqueness indicator, not a calibrated re-identification probability.",
    }
