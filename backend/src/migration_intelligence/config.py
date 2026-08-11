from __future__ import annotations

import os

from dotenv import load_dotenv

load_dotenv()


class Settings:
    environment: str
    debug: bool
    host: str
    port: int
    database_url: str
    secret_key: str
    allowed_hosts: list[str]
    cors_origins: list[str]
    rate_limit_per_minute: int
    llm_provider: str
    llm_model: str
    local_base_url: str

    def __init__(self) -> None:
        self.environment = os.getenv("APP_ENV", "development")
        self.debug = os.getenv("APP_DEBUG", "true").lower() in ("true", "1", "yes")
        self.host = os.getenv("APP_HOST", "0.0.0.0")
        self.port = int(os.getenv("APP_PORT", "8000"))
        default_db = (
            "sqlite+aiosqlite:///test.db"
            if self.environment == "test"
            else "sqlite+aiosqlite:///local.db"
        )
        self.database_url = os.getenv("DATABASE_URL", default_db)
        self.secret_key = os.getenv("APP_SECRET_KEY", "change-me-in-production")
        raw_allowed = os.getenv("APP_ALLOWED_HOSTS", "localhost,127.0.0.1")
        self.allowed_hosts = [h.strip() for h in raw_allowed.split(",") if h.strip()]
        raw_cors = os.getenv("APP_CORS_ORIGINS", "http://localhost:5173")
        self.cors_origins = [h.strip() for h in raw_cors.split(",") if h.strip()]
        self.rate_limit_per_minute = int(os.getenv("APP_RATE_LIMIT", "60"))
        self.llm_provider = os.getenv("LLM_PROVIDER", "")
        self.llm_model = os.getenv("LLM_MODEL", "gemini-2.5-flash-lite")
        self.local_base_url = os.getenv("LOCAL_BASE_URL", "")


settings = Settings()
