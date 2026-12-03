"""FastAPI service layer bridging documents, DB chunks, FAISS, and RAG QA."""

from __future__ import annotations

from functools import lru_cache
from pathlib import Path

from sqlalchemy.orm import Session

from backend.app.core.config import Settings
from backend.app.schemas.rag import RagAskResponse, RagCitationResponse
from document_processing.ocr import PageText
from rag.embedder import SentenceTransformerEmbedder
from rag.generator import ExtractiveFallbackGenerator, LocalHuggingFaceGenerator
from rag.pipeline import answer_question, index_document_chunks, remove_document_chunks
from rag.retriever import FaissVectorStore


@lru_cache(maxsize=2)
def _cached_embedder(model_name: str) -> SentenceTransformerEmbedder:
    return SentenceTransformerEmbedder(model_name=model_name)


@lru_cache(maxsize=4)
def _cached_vector_store(index_path: str, dimension: int) -> FaissVectorStore:
    return FaissVectorStore(Path(index_path), dimension=dimension)


@lru_cache(maxsize=2)
def _cached_generator(model_name: str):
    try:
        return LocalHuggingFaceGenerator(model_name=model_name)
    except Exception:
        return ExtractiveFallbackGenerator()


def get_rag_components(settings: Settings):
    """Return cached embedder, FAISS store, and local generator instances."""
    embedder = _cached_embedder(settings.rag_embedding_model)
    store = _cached_vector_store(
        str(settings.faiss_index_path.resolve()), embedder.dimension
    )
    generator = _cached_generator(settings.rag_generator_model)
    return embedder, store, generator


def index_uploaded_document(
    db: Session,
    *,
    settings: Settings,
    pages: list[PageText],
    document_id: str,
    owner_id: str,
    document_name: str,
    category: str,
) -> int:
    """Chunk, embed, and index an uploaded document for the owning user."""
    embedder = _cached_embedder(settings.rag_embedding_model)
    store = _cached_vector_store(
        str(settings.faiss_index_path.resolve()), embedder.dimension
    )
    return index_document_chunks(
        db,
        vector_store=store,
        embedder=embedder,
        pages=pages,
        document_id=document_id,
        owner_id=owner_id,
        document_name=document_name,
        category=category,
    )


def remove_document_from_rag(
    db: Session,
    *,
    settings: Settings,
    document_id: str,
    owner_id: str,
) -> int:
    """Remove deleted document chunks from DB and FAISS."""
    if not settings.faiss_index_path.exists():
        return 0
    store = _cached_vector_store(str(settings.faiss_index_path.resolve()), 384)
    return remove_document_chunks(
        db,
        vector_store=store,
        document_id=document_id,
        owner_id=owner_id,
    )


def ask_user_documents(
    db: Session,
    *,
    settings: Settings,
    question: str,
    owner_id: str,
    document_id: str | None = None,
    top_k: int = 4,
) -> RagAskResponse:
    """Run user-scoped grounded RAG over owned documents."""
    embedder, store, generator = get_rag_components(settings)
    result = answer_question(
        db,
        vector_store=store,
        embedder=embedder,
        generator=generator,
        question=question,
        owner_id=owner_id,
        document_id=document_id,
        top_k=top_k,
        min_similarity=settings.rag_min_similarity,
    )
    return RagAskResponse(
        grounded=result.grounded,
        answer=result.answer,
        citations=[
            RagCitationResponse(
                document_id=c.document_id,
                document_name=c.document_name,
                page=c.page,
                snippet=c.snippet,
                score=c.score,
            )
            for c in result.citations
        ],
        model_name=result.model_name,
    )
