"""Secure selective retrieval. Deterministic rules only; NO ML decides access.

Authorization is inside the SQL itself (ownership / teacher assignment join), so
records the caller may not see are never read from the database. The caller passes
`run_query(sql, params) -> list[dict]`, keeping this module DB-driver independent.
"""
from dataclasses import dataclass
from typing import Callable

DENIED = {"status": "denied", "detail": "No accessible record for this request."}  # identical for 'not found' and 'forbidden'

STUDENT_FIELDS = ("full_name", "student_code", "department", "classroom", "seat_row", "seat_col")
TEACHER_FIELDS = ("full_name", "student_code", "department")  # no contact data, no seat for other kinds of role
ALLOWED_FIELDS = {"student": set(STUDENT_FIELDS), "teacher": set(TEACHER_FIELDS)}

_BASE = """
SELECT s.full_name AS full_name, s.student_code AS student_code, s.department AS department,
       c.code AS classroom, sa.seat_row AS seat_row, sa.seat_col AS seat_col,
       s.user_id AS _owner
FROM seating_assignments sa
JOIN classrooms c ON c.id = sa.classroom_id
JOIN students s ON s.id = sa.student_id
"""
_WHERE = " WHERE c.code = :classroom AND sa.seat_row = :row AND sa.seat_col = :col"

SQL_STUDENT = _BASE + _WHERE + " AND s.user_id = :uid LIMIT 2"
SQL_TEACHER = (_BASE + " JOIN teacher_classrooms tc ON tc.classroom_id = c.id AND tc.teacher_user_id = :uid"
               + _WHERE + " LIMIT 2")
SQL_MY_RECORD = _BASE + " WHERE s.user_id = :uid LIMIT 2"


@dataclass
class Principal:
    user_id: int
    role: str
    jti: str = ""
    exp: int = 0


class GuardViolation(Exception):
    pass


def privacy_guard(rows: list[dict], p: Principal) -> dict | None:
    """Final, separate enforcement layer. Raises on anything unsafe."""
    if not rows:
        return None
    if len(rows) > 1:
        raise GuardViolation("multiple records returned")
    row = dict(rows[0])
    owner = row.pop("_owner", None)
    allowed = ALLOWED_FIELDS.get(p.role)
    if allowed is None:
        raise GuardViolation("role has no disclosure policy")
    if p.role == "student" and owner != p.user_id:
        raise GuardViolation("record not owned by requester")
    extra = set(row) - allowed
    if p.role == "teacher":
        row = {k: v for k, v in row.items() if k in allowed}  # data minimisation
    elif extra:
        raise GuardViolation("response exceeds permitted fields")
    return row


def retrieve_seat(run_query: Callable, p: Principal, classroom: str, row: int, col: int) -> dict:
    params = {"classroom": classroom, "row": int(row), "col": int(col), "uid": p.user_id}
    if p.role == "student":
        sql = SQL_STUDENT
    elif p.role == "teacher":
        sql = SQL_TEACHER
    else:
        return dict(DENIED)  # admin/auditor get no student PII by default (deny-by-default)
    rows = run_query(sql, params)
    try:
        rec = privacy_guard(rows, p)
    except GuardViolation:
        return {**DENIED, "_guard_violation": True}  # flag stripped by API layer, logged as security event
    return dict(DENIED) if rec is None else {"status": "ok", "record": rec,
                                             "privacy": {"records_returned": 1, "other_records_returned": 0}}


def my_record(run_query: Callable, p: Principal) -> dict:
    if p.role != "student":
        return dict(DENIED)
    rows = run_query(SQL_MY_RECORD, {"uid": p.user_id})
    try:
        rec = privacy_guard(rows, p)
    except GuardViolation:
        return {**DENIED, "_guard_violation": True}
    return dict(DENIED) if rec is None else {"status": "ok", "record": rec,
                                             "privacy": {"records_returned": 1, "other_records_returned": 0}}
