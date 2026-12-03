from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field, ConfigDict
from sqlalchemy import text
from ..services import audit, retrieval
from .deps import get_conn, current_principal

router = APIRouter(prefix="/api/classroom", tags=["classroom"])


class SeatQuery(BaseModel):
    model_config = ConfigDict(extra="forbid")
    classroom: str = Field(pattern=r"^[A-Z]-\d{3}$")
    row: int = Field(ge=1, le=20)
    col: int = Field(ge=1, le=20)


def _runner(conn):
    return lambda sql, params: [dict(r) for r in conn.execute(text(sql), params).mappings().all()]


def _finish(conn, p, result, action):
    violated = result.pop("_guard_violation", False)
    if violated:
        audit.security_event(conn, p.user_id, "privacy_guard_violation", action)
    audit.log(conn, p.user_id, action, "success" if result["status"] == "ok" else "denied")
    return result


@router.post("/retrieve")
def retrieve(q: SeatQuery, p=Depends(current_principal), conn=Depends(get_conn)):
    # Always HTTP 200 with the same 'denied' body for missing vs. forbidden => no existence leak.
    res = retrieval.retrieve_seat(_runner(conn), p, q.classroom, q.row, q.col)
    return _finish(conn, p, res, "classroom_retrieve")


@router.get("/my-record")
def my_record(p=Depends(current_principal), conn=Depends(get_conn)):
    return _finish(conn, p, retrieval.my_record(_runner(conn), p), "my_record")
