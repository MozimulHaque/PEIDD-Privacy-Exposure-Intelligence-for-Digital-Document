from datetime import datetime, timezone
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, EmailStr, ConfigDict
from sqlalchemy import select, insert
from ..core.config import get_settings
from ..database.schema import users, revoked_tokens
from ..security.auth import (hash_password, verify_password, create_token, validate_password_strength, LoginThrottle)
from ..services import audit
from .deps import get_conn, current_principal

router = APIRouter(prefix="/api/auth", tags=["auth"])
throttle = LoginThrottle()


class Credentials(BaseModel):
    model_config = ConfigDict(extra="forbid")  # blocks mass assignment (e.g. a 'role' field)
    email: EmailStr
    password: str


@router.post("/register", status_code=201)
def register(body: Credentials, conn=Depends(get_conn)):
    try:
        validate_password_strength(body.password)
    except ValueError as e:
        raise HTTPException(422, str(e))
    if conn.execute(select(users.c.id).where(users.c.email == body.email.lower())).first():
        raise HTTPException(409, "Registration failed")  # generic; avoids confirming account existence
    conn.execute(insert(users).values(email=body.email.lower(), password_hash=hash_password(body.password), role="student"))
    return {"status": "registered", "role": "student"}  # privileged roles are assigned by admins only


@router.post("/login")
def login(body: Credentials, conn=Depends(get_conn)):
    key = body.email.lower()
    if throttle.blocked(key):
        raise HTTPException(429, "Too many attempts. Try later.")
    row = conn.execute(select(users).where(users.c.email == key)).mappings().first()
    if not row or not verify_password(body.password, row["password_hash"]):
        throttle.record_failure(key)
        audit.log(conn, row["id"] if row else None, "login", "failure")
        audit.security_event(conn, row["id"] if row else None, "failed_login")
        raise HTTPException(401, "Invalid credentials")
    throttle.reset(key)
    s = get_settings()
    token, _ = create_token(s.jwt_secret, row["id"], row["role"], s.access_token_minutes)
    audit.log(conn, row["id"], "login", "success")
    return {"access_token": token, "token_type": "bearer", "expires_in": s.access_token_minutes * 60}


@router.post("/logout")
def logout(p=Depends(current_principal), conn=Depends(get_conn)):
    conn.execute(insert(revoked_tokens).values(jti=p.jti, expires_at=datetime.fromtimestamp(p.exp, timezone.utc).replace(tzinfo=None)))
    audit.log(conn, p.user_id, "logout", "success")
    return {"status": "logged_out"}


@router.post("/refresh")
def refresh(p=Depends(current_principal), conn=Depends(get_conn)):
    s = get_settings()
    conn.execute(insert(revoked_tokens).values(jti=p.jti, expires_at=datetime.fromtimestamp(p.exp, timezone.utc).replace(tzinfo=None)))
    token, _ = create_token(s.jwt_secret, p.user_id, p.role, s.access_token_minutes)
    return {"access_token": token, "token_type": "bearer", "expires_in": s.access_token_minutes * 60}
