"""FastAPI application entry point for DocuSense AI."""

from __future__ import annotations

from contextlib import asynccontextmanager

from fastapi import Depends, FastAPI
from fastapi.middleware.cors import CORSMiddleware

from backend.app.api.auth import router as auth_router
from backend.app.api.classification import router as classification_router
from backend.app.api.documents import router as documents_router
from backend.app.api.rag import router as rag_router
from backend.app.core.config import Settings, get_settings
from backend.app.database.session import engine, init_db
from backend.app.schemas.document import HealthResponse
from backend.app.services.ml_service import get_classifier_health
from document_processing.ocr import is_tesseract_available


@asynccontextmanager
async def lifespan(_app: FastAPI):
    settings = get_settings()
    settings.upload_dir.mkdir(parents=True, exist_ok=True)
    settings.faiss_index_path.parent.mkdir(parents=True, exist_ok=True)
    init_db()
    yield


def create_app() -> FastAPI:
    settings = get_settings()
    app = FastAPI(
        title=settings.app_name,
        version=settings.app_version,
        description=(
            "Modular monolithic backend for DocuSense AI with JWT authentication "
            "and grounded FAISS RAG."
        ),
        lifespan=lifespan,
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    @app.get("/api/health", response_model=HealthResponse, tags=["health"])
    def health(current_settings: Settings = Depends(get_settings)) -> HealthResponse:
        clf_ok, clf_version = get_classifier_health(current_settings)
        return HealthResponse(
            status="ok",
            app_name=current_settings.app_name,
            version=current_settings.app_version,
            app_mode=current_settings.app_mode,
            database_dialect=engine.dialect.name,
            tesseract_available=is_tesseract_available(current_settings.tesseract_cmd),
            classifier_loaded=clf_ok,
            classifier_version=clf_version,
        )

    app.include_router(auth_router)
    app.include_router(documents_router)
    app.include_router(classification_router)
    app.include_router(rag_router)
    return app


app = create_app()
