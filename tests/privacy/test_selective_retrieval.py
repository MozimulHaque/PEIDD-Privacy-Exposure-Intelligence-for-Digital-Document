"""Privacy tests for classroom retrieval (stdlib sqlite3 + the SAME SQL used in production).
Run: python -m pytest tests -v     (or: python -m unittest discover -s tests -t .)
"""
import json, sqlite3, unittest
from backend.app.services.retrieval import Principal, retrieve_seat, my_record, DENIED, privacy_guard, GuardViolation

DDL = """
CREATE TABLE classrooms(id INTEGER PRIMARY KEY, code TEXT);
CREATE TABLE students(id INTEGER PRIMARY KEY, user_id INTEGER, student_code TEXT, full_name TEXT, department TEXT);
CREATE TABLE seating_assignments(id INTEGER PRIMARY KEY, classroom_id INTEGER, student_id INTEGER, seat_row INTEGER, seat_col INTEGER);
CREATE TABLE teacher_classrooms(teacher_user_id INTEGER, classroom_id INTEGER);
"""
NAMES = [f"Student{chr(65 + i // 26)}{chr(65 + i % 26)}Surname" for i in range(40)]  # unique, greppable


def make_db():
    db = sqlite3.connect(":memory:"); db.row_factory = sqlite3.Row
    db.executescript(DDL)
    db.execute("INSERT INTO classrooms VALUES (1,'A-204')")
    for i in range(40):  # user ids 1..40 are students; 100 = teacher in A-204; 101 = teacher elsewhere
        db.execute("INSERT INTO students VALUES (?,?,?,?,?)", (i + 1, i + 1, f"STU{1000+i}", NAMES[i], "CS"))
        db.execute("INSERT INTO seating_assignments VALUES (?,?,?,?,?)", (i + 1, 1, i + 1, i // 8 + 1, i % 8 + 1))
    db.execute("INSERT INTO teacher_classrooms VALUES (100,1)")
    return db


def runner(db):
    return lambda sql, params: [dict(r) for r in db.execute(sql, params).fetchall()]


class SelectiveRetrieval(unittest.TestCase):
    def setUp(self):
        self.db = make_db(); self.q = runner(self.db)
        self.alice = Principal(user_id=1, role="student")  # sits at row 1, col 1

    def test1_student_gets_own_record_only(self):
        r = retrieve_seat(self.q, self.alice, "A-204", 1, 1)
        self.assertEqual(r["status"], "ok")
        self.assertEqual(r["record"]["full_name"], NAMES[0])
        self.assertNotIn("_owner", r["record"])
        self.assertEqual(r["privacy"]["other_records_returned"], 0)

    def test2_and_3_other_seat_denied_no_leak(self):
        for i in range(1, 40):  # every other seat
            r = retrieve_seat(self.q, self.alice, "A-204", i // 8 + 1, i % 8 + 1)
            self.assertEqual(r, DENIED)
            self.assertNotIn(NAMES[i], json.dumps(r))

    def test_nonexistent_seat_indistinguishable_from_forbidden(self):
        self.assertEqual(retrieve_seat(self.q, self.alice, "A-204", 9, 9), retrieve_seat(self.q, self.alice, "A-204", 2, 2))

    def test4_no_bulk_retrieval_possible(self):
        for r_, c_ in [(0, 0), (-1, -1), (1, 1)]:
            res = retrieve_seat(self.q, self.alice, "A-204", r_, c_)
            self.assertLessEqual(len(json.dumps(res)), 400)
        # SQL injection attempt in classroom id is bound as a parameter, so it matches nothing
        self.assertEqual(retrieve_seat(self.q, self.alice, "A-204' OR '1'='1", 1, 1), DENIED)

    def test5_teacher_scope(self):
        t = Principal(user_id=100, role="teacher")
        r = retrieve_seat(self.q, t, "A-204", 3, 4)
        self.assertEqual(r["status"], "ok")
        self.assertEqual(set(r["record"]), {"full_name", "student_code", "department"})
        outsider = Principal(user_id=101, role="teacher")
        self.assertEqual(retrieve_seat(self.q, outsider, "A-204", 3, 4), DENIED)

    def test_admin_and_auditor_get_no_student_pii(self):
        for role in ("admin", "auditor"):
            self.assertEqual(retrieve_seat(self.q, Principal(999, role), "A-204", 1, 1), DENIED)

    def test_my_record(self):
        self.assertEqual(my_record(self.q, Principal(7, "student"))["record"]["full_name"], NAMES[6])
        self.assertEqual(my_record(self.q, Principal(100, "teacher")), DENIED)

    def test_guard_blocks_unsafe_responses(self):
        base = {"full_name": "x", "student_code": "y", "department": "z", "classroom": "A", "seat_row": 1, "seat_col": 1}
        with self.assertRaises(GuardViolation):
            privacy_guard([{**base, "_owner": 2}], self.alice)            # not owner
        with self.assertRaises(GuardViolation):
            privacy_guard([{**base, "_owner": 1}, {**base, "_owner": 1}], self.alice)  # >1 record
        with self.assertRaises(GuardViolation):
            privacy_guard([{**base, "_owner": 1, "phone": "123"}], self.alice)  # extra field

    def test_leakage_measure_across_all_requests(self):
        """Student i requests every seat: only own name may ever appear in any response."""
        leaks = 0
        for uid in range(1, 41):
            p = Principal(uid, "student")
            for r_ in range(1, 6):
                for c_ in range(1, 9):
                    blob = json.dumps(retrieve_seat(self.q, p, "A-204", r_, c_))
                    leaks += sum(1 for j, n in enumerate(NAMES) if n in blob and j != uid - 1)
        self.assertEqual(leaks, 0)


if __name__ == "__main__":
    unittest.main()
