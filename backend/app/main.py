from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
from .core.config import get_settings
from .database.schema import make_engine, metadata
from .api import auth, classroom, analyze, security_center


def create_app() -> FastAPI:
    s = get_settings()
    app = FastAPI(title="PRIVEX", docs_url=None, redoc_url=None)  # enable docs only in dev
    app.state.engine = make_engine(s.database_url)
    metadata.create_all(app.state.engine)  # use Alembic migrations in production

    app.add_middleware(CORSMiddleware, allow_origins=list(s.cors_origins), allow_credentials=False,
                       allow_methods=["GET", "POST"], allow_headers=["Authorization", "Content-Type"])

    @app.middleware("http")
    async def security_headers(request: Request, call_next):
        resp = await call_next(request)
        content_security_policy = "default-src 'none'; frame-ancestors 'none'"
        if not request.url.path.startswith("/api/"):
            content_security_policy = ("default-src 'self'; script-src 'self'; style-src 'self'; "
                                       "img-src 'self' data:; font-src 'self'; connect-src 'self'; "
                                       "frame-ancestors 'none'")
        resp.headers.update({"X-Content-Type-Options": "nosniff", "X-Frame-Options": "DENY",
                             "Referrer-Policy": "no-referrer", "Cache-Control": "no-store",
                             "Content-Security-Policy": content_security_policy})
        return resp

    @app.exception_handler(Exception)
    async def hide_errors(request: Request, exc: Exception):
        return JSONResponse({"detail": "Internal error"}, status_code=500)  # no internals / PII in errors

    for r in (auth.router, classroom.router, analyze.router, security_center.router):
        app.include_router(r)

    frontend_dist = Path(__file__).resolve().parents[2] / "frontend" / "dist"
    if frontend_dist.is_dir():
        app.mount("/", StaticFiles(directory=str(frontend_dist), html=True), name="frontend")

    return app


app = create_app()
