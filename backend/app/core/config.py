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
    app_version: str = "0.3.0"
    app_mode: str = "authenticated"

    # Override JWT_SECRET_KEY in `.env` for any non-local deployment (min 32 bytes for HS256).
    jwt_secret_key: str = "dev-only-change-me-in-env-docusense-32byte-key"
    jwt_algorithm: str = "HS256"
    jwt_expire_minutes: int = 1440

    # Set `postgresql+psycopg://user:password@localhost:5432/docusense_ai` for PostgreSQL.
    # Defaults to a local git-ignored SQLite file when PostgreSQL is not configured.
    database_url: str = "sqlite:///./storage/docusense_dev.db"

    upload_dir: Path = Path("storage/uploads")
    faiss_index_path: Path = Path("storage/vector_indexes/docusense.faiss")
    models_dir: Path = Path("models")
    results_dir: Path = Path("results")
    max_upload_bytes: int = 10 * 1024 * 1024  # 10 MB

    # RAG settings (local-first; hosted disabled by default)
    rag_embedding_model: str = "sentence-transformers/all-MiniLM-L6-v2"
    rag_generator_model: str = "google/flan-t5-small"
    rag_generator_mode: str = "local"
    allow_hosted_rag: bool = False
    rag_min_similarity: float = 0.25

    tesseract_cmd: str | None = None
    cors_origins: list[str] = [
        "http://localhost:5173",
        "http://127.0.0.1:5173",
    ]


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """Return cached runtime settings instance."""
    return Settings()
