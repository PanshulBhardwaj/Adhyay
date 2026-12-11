"""Application configuration.

All secrets come from environment variables (or a local, git-ignored .env file).
Nothing in this module has a usable production default for a secret.
"""
from __future__ import annotations

from functools import lru_cache
from typing import Literal

from pydantic import Field, SecretStr, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    environment: Literal["development", "test", "production"] = "development"
    app_name: str = "Adhyay"
    api_prefix: str = "/api/v1"
    frontend_origin: str = "http://localhost:3000"

    # Database
    database_url: str = "postgresql+psycopg://adhyay:adhyay@localhost:5432/adhyay"

    # Auth (Supabase). Either a JWKS URL (asymmetric keys, recommended) or the legacy HS256 secret.
    supabase_url: str = ""
    supabase_jwks_url: str = ""
    supabase_jwt_secret: SecretStr = SecretStr("")
    supabase_jwt_audience: str = "authenticated"
    supabase_service_role_key: SecretStr = SecretStr("")

    # Storage
    storage_backend: Literal["local", "supabase"] = "local"
    local_storage_root: str = "./var/storage"
    supabase_storage_bucket: str = "study-materials"
    signed_url_ttl_seconds: int = Field(default=120, ge=10, le=900)

    # Jobs
    redis_url: str = "redis://localhost:6379/0"
    celery_task_always_eager: bool = False

    # LLM (provider-agnostic)
    llm_provider: Literal["anthropic", "openai_compatible", "disabled"] = "disabled"
    llm_api_key: SecretStr = SecretStr("")
    llm_base_url: str = ""
    llm_model_reasoning: str = "claude-sonnet-5-5"
    llm_model_fast: str = "claude-haiku-5-5"
    llm_timeout_seconds: int = 120
    llm_max_output_tokens: int = 8000

    # Upload limits
    max_upload_bytes: int = Field(default=25 * 1024 * 1024, gt=0, le=100 * 1024 * 1024)
    max_pdf_pages: int = Field(default=120, gt=0, le=500)
    parser_timeout_seconds: int = Field(default=60, gt=0, le=600)
    parser_memory_limit_mb: int = Field(default=1024, gt=128, le=8192)
    max_extracted_chars: int = Field(default=600_000, gt=1000)

    # Email
    email_backend: Literal["console", "smtp"] = "console"
    smtp_host: str = ""
    smtp_port: int = 587
    smtp_username: str = ""
    smtp_password: SecretStr = SecretStr("")
    email_from: str = "Adhyay <no-reply@example.com>"

    # Privacy
    guardian_token_ttl_hours: int = 72
    document_retention_days: int = 365

    @field_validator("frontend_origin")
    @classmethod
    def _no_trailing_slash(cls, v: str) -> str:
        return v.rstrip("/")

    @property
    def is_production(self) -> bool:
        return self.environment == "production"


@lru_cache
def get_settings() -> Settings:
    s = Settings()
    if s.is_production:
        if not (s.supabase_jwks_url or s.supabase_jwt_secret.get_secret_value()):
            raise RuntimeError("Production requires SUPABASE_JWKS_URL or SUPABASE_JWT_SECRET")
        if s.storage_backend == "local":
            raise RuntimeError("Production must use private object storage, not local disk")
    return s
