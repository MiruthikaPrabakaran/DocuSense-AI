"""Application settings loaded from environment variables or `.env`."""

from __future__ import annotations

from functools import lru_cache
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """DocuSense AI backend runtime configuration."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    app_name: str = "DocuSense AI API"
    app_version: str = "0.2.0"
    app_mode: str = "local_single_user"
    default_owner_id: str = "local-dev"

    # Set `postgresql+psycopg://user:password@localhost:5432/docusense` for PostgreSQL.
    # Defaults to a local git-ignored SQLite file when PostgreSQL is not configured.
    database_url: str = "sqlite:///./storage/docusense_dev.db"

    upload_dir: Path = Path("storage/uploads")
    models_dir: Path = Path("models")
    results_dir: Path = Path("results")
    max_upload_bytes: int = 10 * 1024 * 1024  # 10 MB

    tesseract_cmd: str | None = None
    cors_origins: list[str] = [
        "http://localhost:5173",
        "http://127.0.0.1:5173",
    ]


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """Return cached runtime settings instance."""
    return Settings()
