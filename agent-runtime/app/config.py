from __future__ import annotations

import os
from dataclasses import dataclass


@dataclass(frozen=True)
class Settings:
    app_env: str = os.getenv("APP_ENV", "development")
    host: str = os.getenv("HOST", "0.0.0.0")
    port: int = int(os.getenv("PORT", "8000"))

    database_url: str = os.getenv("DATABASE_URL", "postgresql://postgres:postgres@localhost:5432/money_mentor")
    redis_url: str = os.getenv("REDIS_URL", "redis://localhost:6379/0")

    gemini_api_key: str = os.getenv("GEMINI_API_KEY", "")
    gemini_model: str = os.getenv("GEMINI_MODEL", "gemini-2.0-flash")

    parser_cache_ttl_seconds: int = int(os.getenv("PARSER_CACHE_TTL_SECONDS", "3600"))
    node_timeout_seconds: int = int(os.getenv("NODE_TIMEOUT_SECONDS", "35"))
    rebalancing_llm_timeout_seconds: int = int(os.getenv("REBALANCING_LLM_TIMEOUT_SECONDS", "8"))


settings = Settings()
