from __future__ import annotations

import os
from pathlib import Path


BASE_DIR = Path(__file__).resolve().parents[2]
DATABASE_DIR = BASE_DIR / "database"
DATABASE_DIR.mkdir(parents=True, exist_ok=True)


class Settings:
    def __init__(self) -> None:
        default_db = f"sqlite:///{(DATABASE_DIR / 'app.db').as_posix()}"
        self.app_name = os.getenv("APP_NAME", "Natural Language SQL Generator")
        self.api_prefix = os.getenv("API_PREFIX", "/api")
        self.database_url = os.getenv("DATABASE_URL", default_db)
        self.jwt_secret = os.getenv("JWT_SECRET", "change-me-in-production")
        self.access_token_expiry_minutes = int(os.getenv("ACCESS_TOKEN_EXPIRY_MINUTES", "720"))
        self.default_row_limit = int(os.getenv("DEFAULT_ROW_LIMIT", "100"))
        self.max_row_limit = int(os.getenv("MAX_ROW_LIMIT", "500"))
        self.query_timeout_seconds = int(os.getenv("QUERY_TIMEOUT_SECONDS", "10"))
        self.llm_provider = os.getenv("LLM_PROVIDER", "heuristic").lower()
        self.openai_base_url = os.getenv("OPENAI_BASE_URL", "https://api.openai.com/v1")
        self.openai_api_key = os.getenv("OPENAI_API_KEY", "")
        self.openai_model = os.getenv("OPENAI_MODEL", "gpt-4o-mini")
        self.ollama_base_url = os.getenv("OLLAMA_BASE_URL", "http://localhost:11434")
        self.ollama_model = os.getenv("OLLAMA_MODEL", "llama3.1")
        origins = os.getenv("CORS_ORIGINS", "http://localhost:3000,http://127.0.0.1:3000")
        self.cors_origins = [origin.strip() for origin in origins.split(",") if origin.strip()]


settings = Settings()
