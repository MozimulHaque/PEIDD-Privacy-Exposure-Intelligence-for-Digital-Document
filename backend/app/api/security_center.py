from fastapi import APIRouter, Depends
from sqlalchemy import select
from ..database.schema import audit_logs, security_events
from .deps import get_conn, require_roles

router = APIRouter(prefix="/api/security", tags=["security"])
AUD = require_roles("auditor", "admin")


@router.get("/audit")
def audit(conn=Depends(get_conn), p=Depends(AUD)):
    rows = conn.execute(select(audit_logs.c.ts, audit_logs.c.user_id, audit_logs.c.action, audit_logs.c.outcome)
                        .order_by(audit_logs.c.id.desc()).limit(100)).mappings().all()
    return [dict(r) for r in rows]  # no private student data is ever stored in audit rows


@router.get("/events")
def events(conn=Depends(get_conn), p=Depends(AUD)):
    rows = conn.execute(select(security_events.c.ts, security_events.c.kind).order_by(security_events.c.id.desc()).limit(100)).mappings().all()
    return [dict(r) for r in rows]
