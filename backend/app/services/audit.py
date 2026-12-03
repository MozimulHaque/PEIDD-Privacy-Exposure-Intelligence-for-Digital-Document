import hashlib
from sqlalchemy import select, insert
from ..database.schema import audit_logs, security_events


def log(conn, user_id, action, outcome, detail=""):
    """Append a hash-chained audit entry. `detail` must never contain raw PII."""
    prev = conn.execute(select(audit_logs.c.entry_hash).order_by(audit_logs.c.id.desc()).limit(1)).scalar()
    h = hashlib.sha256(f"{prev}|{user_id}|{action}|{outcome}|{detail}".encode()).hexdigest()
    conn.execute(insert(audit_logs).values(user_id=user_id, action=action, outcome=outcome,
                                           detail=detail[:200], prev_hash=prev, entry_hash=h))


def security_event(conn, user_id, kind, detail=""):
    conn.execute(insert(security_events).values(user_id=user_id, kind=kind, detail=detail[:200]))
