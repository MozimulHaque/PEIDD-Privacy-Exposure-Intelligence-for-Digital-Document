import unittest
import pandas as pd
from ml_engine.pii_detection.detector import detect
from ml_engine.relationship_analyzer.graph import annotate_records, build_graph, identifying_combinations, graph_to_json
from ml_engine.risk_prediction.scoring import score
from ml_engine.anonymization.anonymizer import anonymize
from ml_engine.quasi_identifier.kanon import k_anonymity
from ml_engine.quasi_identifier.contextual_risk import attributes_from_entities, estimate_contextual_risk

DOC = ("Name: Rahul Sharma, Student ID: STU1234, Phone: 9876543210\n"
       "Email: rahul@example.com, Classroom: A-204, Row 3, Column 4, Department: Computer Science\n")
INERT = "The quarterly meeting is scheduled for next week in the main hall.\n"


class Engine(unittest.TestCase):
    def ents(self, t):
        return annotate_records(t, [e.to_dict() for e in detect(t)])

    def test_detection_categories(self):
        cats = {e["category"] for e in self.ents(DOC)}
        for c in ("PERSON", "PHONE", "EMAIL", "STUDENT_ID", "CLASSROOM", "SEAT_ROW", "SEAT_COL", "DEPARTMENT"):
            self.assertIn(c, cats)

    def test_no_pii_in_inert_text(self):
        self.assertEqual(self.ents(INERT), [])
        self.assertEqual(score([], [])["score"], 0)

    def test_quasi_only_combination_scores_and_explains(self):
        t = "Name: Rahul Sharma\nClassroom: A-204, Row 3, Column 4\n"
        e = self.ents("Name: Rahul Sharma, Classroom: A-204, Row 3, Column 4\n")
        combos = identifying_combinations(e)
        self.assertEqual(len(combos), 1)
        r = score(e, combos)
        self.assertGreater(r["score"], score(e, [])["score"])
        self.assertIn("combination", r["explanation"])

    def test_risk_ordering(self):
        full, inert = self.ents(DOC), self.ents(INERT)
        self.assertGreater(score(full, identifying_combinations(full))["score"], score(inert, [])["score"])
        self.assertEqual(score(full, identifying_combinations(full))["level"], "Critical")

    def test_graph_json_never_contains_raw_text(self):
        e = self.ents(DOC)
        blob = str(graph_to_json(build_graph(e)))
        self.assertNotIn("Rahul", blob); self.assertNotIn("9876543210", blob)

    def test_anonymization_levels(self):
        e = [x for x in self.ents(DOC)]
        basic = anonymize(DOC, e, "basic")["text"]; strict = anonymize(DOC, e, "strict")["text"]
        self.assertNotIn("rahul@example.com", basic); self.assertIn("Rahul", basic)  # basic keeps names
        for secret in ("Rahul", "9876543210", "rahul@example.com", "STU1234", "A-204"):
            self.assertNotIn(secret, strict)
        with self.assertRaises(ValueError):
            anonymize(DOC, e, "bogus")

    def test_k_anonymity(self):
        df = pd.DataFrame({"dept": ["CS", "CS", "EE"], "row": [1, 1, 2]})
        r = k_anonymity(df, ["dept", "row"])
        self.assertEqual((r["k"], r["unique_rows"]), (1, 1))

    def test_population_uniqueness_and_minimal_transformation(self):
        population = [
            {"DEPARTMENT": "Computer Science", "CLASSROOM": "A-204", "SEAT_ROW": "3", "SEAT_COL": str(col)}
            for col in range(1, 9)
        ]
        attributes = {
            "DEPARTMENT": "Computer Science",
            "CLASSROOM": "A-204",
            "SEAT_ROW": "3",
            "SEAT_COL": "4",
        }
        result = estimate_contextual_risk(attributes, population, target_k=5)

        self.assertEqual(result["matching_records"], 1)
        self.assertEqual(result["risk_score"], 100)
        self.assertEqual(result["recommendation"]["status"], "recommended")
        self.assertEqual(result["recommendation"]["categories_to_transform"], ["SEAT_COL"])
        self.assertEqual(result["recommendation"]["matching_records_after"], 8)
        self.assertEqual(result["recommendation"]["risk_score_after"], 12.5)

    def test_population_values_normalize_seat_labels(self):
        population = [{"SEAT_ROW": "3", "SEAT_COL": "4"}]
        attributes, ambiguous = attributes_from_entities(self.ents("Row 3, Column 4"))
        result = estimate_contextual_risk(
            attributes,
            population,
            target_k=2,
        )
        self.assertEqual(result["matching_records"], 1)
        self.assertEqual(ambiguous, [])

    def test_recommendation_minimizes_cost_not_number_of_fields(self):
        population = [
            {"DEPARTMENT": "Computer Science", "CLASSROOM": "A-204", "SEAT_ROW": "3", "SEAT_COL": "4"},
            {"DEPARTMENT": "Computer Science", "CLASSROOM": "A-204", "SEAT_ROW": "3", "SEAT_COL": "1"},
            {"DEPARTMENT": "Computer Science", "CLASSROOM": "A-204", "SEAT_ROW": "2", "SEAT_COL": "4"},
            {"DEPARTMENT": "Computer Science", "CLASSROOM": "A-204", "SEAT_ROW": "2", "SEAT_COL": "1"},
            {"DEPARTMENT": "Computer Science", "CLASSROOM": "A-204", "SEAT_ROW": "4", "SEAT_COL": "2"},
            {"DEPARTMENT": "Electronics", "CLASSROOM": "A-204", "SEAT_ROW": "3", "SEAT_COL": "4"},
            {"DEPARTMENT": "Electronics", "CLASSROOM": "A-204", "SEAT_ROW": "3", "SEAT_COL": "4"},
            {"DEPARTMENT": "Electronics", "CLASSROOM": "A-204", "SEAT_ROW": "3", "SEAT_COL": "4"},
            {"DEPARTMENT": "Electronics", "CLASSROOM": "A-204", "SEAT_ROW": "3", "SEAT_COL": "4"},
        ]
        result = estimate_contextual_risk(
            {"DEPARTMENT": "Computer Science", "CLASSROOM": "A-204", "SEAT_ROW": "3", "SEAT_COL": "4"},
            population,
            target_k=5,
        )
        self.assertEqual(result["recommendation"]["categories_to_transform"], ["SEAT_COL", "SEAT_ROW"])
        self.assertEqual(result["recommendation"]["information_loss_cost"], 2)

    def test_population_risk_is_unavailable_without_reference_data(self):
        result = estimate_contextual_risk({"DEPARTMENT": "Computer Science"}, [], target_k=5)
        self.assertEqual(result["status"], "unavailable")
        self.assertIsNone(result["risk_score"])
        self.assertIsNone(result["recommendation"])

    def test_targeted_anonymization_suppresses_recommended_identifier(self):
        text = "Classroom: A-204, Row 3, Column 4"
        entities = self.ents(text)
        result = anonymize(text, entities, "basic", categories_to_anonymize={"SEAT_COL"})
        self.assertNotIn("Column 4", result["text"])
        self.assertIn("A-204", result["text"])

    def test_relationships_include_entities_across_paragraph_lines(self):
        text = "Name: Rahul Sharma\nClassroom: A-204, Row 3, Column 4\n\nDepartment: Computer Science"
        entities = self.ents(text)
        first_record = [entity for entity in entities if entity["record"] == 0]
        graph = build_graph(entities)
        self.assertEqual({entity["record"] for entity in first_record}, {0})
        self.assertGreater(graph.number_of_edges(), 0)
        self.assertEqual(entities[-1]["record"], 1)


if __name__ == "__main__":
    unittest.main()
