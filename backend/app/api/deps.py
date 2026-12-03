from fastapi import Depends, HTTPException, Request
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy import select
from ..core.config import get_settings
from ..database.schema import revoked_tokens
from ..security.auth import decode_token
from ..services.retrieval import Principal

bearer = HTTPBearer(auto_error=False)


def get_conn(request: Request):
    with request.app.state.engine.begin() as conn:
        yield conn


def current_principal(creds: HTTPAuthorizationCredentials = Depends(bearer), conn=Depends(get_conn)) -> Principal:
    unauthorized = HTTPException(401, "Not authenticated", headers={"WWW-Authenticate": "Bearer"})
    if creds is None:
        raise unauthorized
    try:
        claims = decode_token(get_settings().jwt_secret, creds.credentials)
    except Exception:
        raise unauthorized
    if conn.execute(select(revoked_tokens.c.jti).where(revoked_tokens.c.jti == claims["jti"])).first():
        raise unauthorized
    return Principal(user_id=int(claims["sub"]), role=claims["role"], jti=claims["jti"], exp=claims["exp"])


def require_roles(*roles):
    def dep(p: Principal = Depends(current_principal)):
        if p.role not in roles:
            raise HTTPException(403, "Forbidden")
        return p
    return dep
