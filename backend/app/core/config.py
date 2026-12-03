import os
from dataclasses import dataclass
from dotenv import load_dotenv


load_dotenv()


@dataclass(frozen=True)
class Settings:
    database_url: str = os.environ.get("DATABASE_URL", "sqlite:///./privex_dev.db")
    jwt_secret: str = os.environ.get("JWT_SECRET", "")
    access_token_minutes: int = int(os.environ.get("ACCESS_TOKEN_MINUTES", "15"))
    cors_origins: tuple = tuple(o for o in os.environ.get("CORS_ORIGINS", "http://localhost:5173").split(",") if o)
    max_upload_mb: int = int(os.environ.get("MAX_UPLOAD_MB", "5"))


def get_settings() -> Settings:
    s = Settings()
    if len(s.jwt_secret) < 32:
        raise RuntimeError("JWT_SECRET must be set (>=32 chars). See .env.example.")
    return s
