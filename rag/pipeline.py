"""End-to-end modular RAG orchestration: indexing, deletion sync, and grounded QA."""

from __future__ import annotations

from dataclasses import dataclass

from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from backend.app.models.chunk import DocumentChunk
from document_processing.ocr import PageText
from rag.chunker import chunk_pages
from rag.embedder import EmbedderProtocol
from rag.generator import AnswerGeneratorProtocol
from rag.retriever import FaissVectorStore
from rag.validator import (
    ABSTENTION_MESSAGE,
    RetrievedChunk,
    validate_retrieved_evidence,
)


@dataclass(frozen=True)
class CitationItem:
    document_id: str
    document_name: str
    page: int
    snippet: str
    score: float


@dataclass(frozen=True)
class RagAnswer:
    grounded: bool
    answer: str
    citations: list[CitationItem]
    model_name: str


def index_document_chunks(
    db: Session,
    *,
    vector_store: FaissVectorStore,
    embedder: EmbedderProtocol,
    pages: list[PageText],
    document_id: str,
    owner_id: str,
    document_name: str,
    category: str,
) -> int:
    """Chunk, persist metadata in DB, embed, and add to FAISS atomically."""
    # Remove any prior chunks for this document if re-indexing
    remove_document_chunks(db, vector_store=vector_store, document_id=document_id, owner_id=owner_id)

    payloads = chunk_pages(
        pages,
        document_id=document_id,
        owner_id=owner_id,
        document_name=document_name,
        category=category,
    )
    if not payloads:
        return 0

    rows = [
        DocumentChunk(
            document_id=p.document_id,
            owner_id=p.owner_id,
            document_name=p.document_name,
            category=p.category,
            page_number=p.page_number,
            chunk_index=p.chunk_index,
            content=p.content,
        )
        for p in payloads
    ]
    db.add_all(rows)
    db.flush()  # Assign DB integer IDs before FAISS insertion

    chunk_ids = [int(row.id) for row in rows]
    vectors = embedder.embed_texts([row.content for row in rows])
    vector_store.add_vectors(chunk_ids, vectors)
    return len(rows)


def remove_document_chunks(
    db: Session,
    *,
    vector_store: FaissVectorStore,
    document_id: str,
    owner_id: str,
) -> int:
    """Delete owned document chunks from DB and synchronize FAISS index."""
    existing_ids = list(
        db.scalars(
            select(DocumentChunk.id).where(
                DocumentChunk.document_id == document_id,
                DocumentChunk.owner_id == owner_id,
            )
        ).all()
    )
    if not existing_ids:
        return 0

    db.execute(
        delete(DocumentChunk).where(
            DocumentChunk.document_id == document_id,
            DocumentChunk.owner_id == owner_id,
        )
    )
    vector_store.remove_vectors([int(cid) for cid in existing_ids])
    return len(existing_ids)


def answer_question(
    db: Session,
    *,
    vector_store: FaissVectorStore,
    embedder: EmbedderProtocol,
    generator: AnswerGeneratorProtocol,
    question: str,
    owner_id: str,
    document_id: str | None = None,
    top_k: int = 4,
    min_similarity: float = 0.25,
) -> RagAnswer:
    """Answer a user question grounded strictly in their own indexed documents."""
    stmt = select(DocumentChunk.id).where(DocumentChunk.owner_id == owner_id)
    if document_id:
        stmt = stmt.where(DocumentChunk.document_id == document_id)
    allowed_ids = [int(cid) for cid in db.scalars(stmt).all()]

    if not allowed_ids:
        return RagAnswer(
            grounded=False,
            answer=ABSTENTION_MESSAGE,
            citations=[],
            model_name=generator.model_name,
        )

    query_vec = embedder.embed_texts([question])[0]
    hits = vector_store.search_scoped(
        query_vec, allowed_chunk_ids=allowed_ids, top_k=top_k
    )
    if not hits:
        return RagAnswer(
            grounded=False,
            answer=ABSTENTION_MESSAGE,
            citations=[],
            model_name=generator.model_name,
        )

    # Layer 2 ownership verification in DB before any chunk text reaches generator
    hit_scores = {h.chunk_id: h.score for h in hits}
    row_stmt = select(DocumentChunk).where(
        DocumentChunk.id.in_(list(hit_scores.keys())),
        DocumentChunk.owner_id == owner_id,
    )
    if document_id:
        row_stmt = row_stmt.where(DocumentChunk.document_id == document_id)
    db_rows = list(db.scalars(row_stmt).all())

    retrieved = [
        RetrievedChunk(
            chunk_id=int(row.id),
            document_id=row.document_id,
            document_name=row.document_name,
            page_number=row.page_number,
            content=row.content,
            score=hit_scores[int(row.id)],
        )
        for row in db_rows
    ]
    retrieved.sort(key=lambda c: c.score, reverse=True)

    check = validate_retrieved_evidence(
        question, retrieved, min_similarity=min_similarity
    )
    if not check.sufficient:
        return RagAnswer(
            grounded=False,
            answer=ABSTENTION_MESSAGE,
            citations=[],
            model_name=generator.model_name,
        )

    answer_text = generator.generate(question, check.accepted_chunks)
    if answer_text == ABSTENTION_MESSAGE:
        return RagAnswer(
            grounded=False,
            answer=ABSTENTION_MESSAGE,
            citations=[],
            model_name=generator.model_name,
        )

    citations = [
        CitationItem(
            document_id=c.document_id,
            document_name=c.document_name,
            page=c.page_number,
            snippet=c.content[:240],
            score=round(c.score, 4),
        )
        for c in check.accepted_chunks
    ]
    return RagAnswer(
        grounded=True,
        answer=answer_text,
        citations=citations,
        model_name=generator.model_name,
    )
