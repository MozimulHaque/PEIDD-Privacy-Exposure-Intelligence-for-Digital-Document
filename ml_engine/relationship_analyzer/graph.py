"""Entity relationship graph (NetworkX).

Entities are grouped by line (a "record"). Within a record, a PERSON is linked to
every other entity. Records with PERSON + >=2 quasi-identifiers (or >=2 direct
identifiers) are flagged as identity-revealing combinations.
"""
import networkx as nx

REL = {
    "CLASSROOM": "located_in", "SEAT_ROW": "occupies_row", "SEAT_COL": "occupies_col",
    "DEPARTMENT": "enrolled_in", "STUDENT_ID": "identified_by", "EMAIL": "contactable_at",
    "PHONE": "contactable_at", "DOB": "born_on", "AADHAAR": "identified_by", "PAN": "identified_by",
}


def annotate_records(text: str, entities: list[dict]) -> list[dict]:
    """Adds a paragraph index to each entity dict; blank lines separate records."""
    spans, pos, record = [], 0, 0
    for line in text.splitlines(True):
        spans.append((pos, pos + len(line), record))
        pos += len(line)
        if not line.strip():
            record += 1
    for e in entities:
        e["record"] = next((idx for a, b, idx in spans if a <= e["start"] < b), 0)
    return entities


def build_graph(entities: list[dict]) -> nx.Graph:
    g = nx.Graph()
    key = lambda e: f'{e["category"]}:{e["start"]}'
    recs: dict[int, list[dict]] = {}
    for e in entities:
        g.add_node(key(e), category=e["category"], sensitivity=e["sensitivity"], record=e.get("record", 0))
        recs.setdefault(e.get("record", 0), []).append(e)
    for ents in recs.values():
        hubs = [e for e in ents if e["category"] == "PERSON"] or ents[:1]
        for hub in hubs:
            for e in ents:
                if e is not hub:
                    g.add_edge(key(hub), key(e), relation=REL.get(e["category"], "associated_with"))
    return g


def identifying_combinations(entities: list[dict]) -> list[dict]:
    recs: dict[int, list[dict]] = {}
    for e in entities:
        recs.setdefault(e.get("record", 0), []).append(e)
    out = []
    for rec, ents in recs.items():
        cats = {e["category"] for e in ents}
        direct = [e for e in ents if e["sensitivity"] == "direct"]
        quasi = [e for e in ents if e["sensitivity"] == "quasi"]
        if ("PERSON" in cats and len(quasi) >= 2) or len(direct) >= 2:
            out.append({"record": rec, "categories": sorted(cats),
                        "reason": "Person/direct identifiers combined with quasi-identifiers can single out one individual."})
    return out


def graph_to_json(g: nx.Graph) -> dict:
    """Safe for frontend: categories/sensitivity only, never the raw entity text."""
    return {"nodes": [{"id": n, **d} for n, d in g.nodes(data=True)],
            "edges": [{"source": a, "target": b, **d} for a, b, d in g.edges(data=True)]}
