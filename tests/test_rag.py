"""Unit and integration tests for modular RAG chunking, FAISS isolation, sync, and abstention."""

from __future__ import annotations

from pathlib import Path

import numpy as np
from sqlalchemy.orm import sessionmaker

from backend.app.database.session import Base, create_db_engine
from backend.app.models.document import DocumentRecord
from document_processing.ocr import PageText
from rag.chunker import chunk_pages
from rag.generator import ExtractiveFallbackGenerator
from rag.pipeline import answer_question, index_document_chunks, remove_document_chunks
from rag.retriever import FaissVectorStore
from rag.validator import ABSTENTION_MESSAGE


class _BagEmbedder:
    dimension = 256

    def embed_texts(self, texts: list[str]) -> np.ndarray:
        vecs = np.zeros((len(texts), self.dimension), dtype=np.float32)
        for idx, text in enumerate(texts):
            for word in text.lower().split():
                bucket = sum((i + 1) * ord(c) for i, c in enumerate(word)) % self.dimension
                vecs[idx, bucket] += 1.0
            norm = float(np.linalg.norm(vecs[idx]))
            if norm > 0:
                vecs[idx] /= norm
            else:
                vecs[idx, 0] = 1.0
        return vecs


def _seed_doc(db, doc_id: str, owner_id: str, filename: str) -> None:
    db.add(
        DocumentRecord(
            id=doc_id,
            owner_id=owner_id,
            filename=filename,
            title=filename,
            file_extension=".txt",
            file_size_bytes=64,
            storage_filename=f"{doc_id}.txt",
            category="Banking & Finance",
            label_id=1,
            confidence=0.95,
            model_version="test",
            status="Valid",
            confirmed_by_user=True,
            extra_metadata={},
            extraction_method="plain_text",
            page_count=2,
            extracted_text="sample",
            preview_excerpt="sample",
        )
    )
    db.flush()


def test_chunk_pages_preserves_page_numbers_and_metadata() -> None:
    pages = [
        PageText(page_number=1, text="First page text. " * 25, method="pymupdf"),
        PageText(page_number=2, text="Second page unique clause.", method="pymupdf"),
    ]
    chunks = chunk_pages(
        pages,
        document_id="doc-1",
        owner_id="user-1",
        document_name="lease.pdf",
        category="Land & Legal / Property",
        max_chars=200,
        overlap_chars=30,
    )
    assert len(chunks) >= 3
    assert chunks[0].page_number == 1
    assert chunks[-1].page_number == 2
    assert all(c.owner_id == "user-1" and c.document_name == "lease.pdf" for c in chunks)


def test_rag_isolation_citations_reindex_deletion_and_abstention(tmp_path: Path) -> None:
    engine = create_db_engine(f"sqlite:///{tmp_path / 'rag_test.db'}")
    Base.metadata.create_all(bind=engine)
    Session = sessionmaker(bind=engine, autoflush=False, autocommit=False, expire_on_commit=False)

    embedder = _BagEmbedder()
    store = FaissVectorStore(tmp_path / "docusense.faiss", dimension=embedder.dimension)
    generator = ExtractiveFallbackGenerator()

    with Session() as db:
        _seed_doc(db, "doc-a", "user-a", "rental_lease.pdf")
        _seed_doc(db, "doc-b", "user-b", "secret_bank.pdf")

        index_document_chunks(
            db,
            vector_store=store,
            embedder=embedder,
            pages=[
                PageText(1, "Monthly license rent is INR 24,000.00 payable on the 5th.", "pymupdf"),
                PageText(2, "Survey reference is SYNTH-SURV-0104 in Vindhyapur.", "pymupdf"),
            ],
            document_id="doc-a",
            owner_id="user-a",
            document_name="rental_lease.pdf",
            category="Land & Legal / Property",
        )
        index_document_chunks(
            db,
            vector_store=store,
            embedder=embedder,
            pages=[PageText(1, "Secret closing balance is INR 9,99,999.00.", "pymupdf")],
            document_id="doc-b",
            owner_id="user-b",
            document_name="secret_bank.pdf",
            category="Banking & Finance",
        )
        db.commit()

        # Grounded answer with exact page citation
        ans_a = answer_question(
            db,
            vector_store=store,
            embedder=embedder,
            generator=generator,
            question="What is the survey reference in Vindhyapur?",
            owner_id="user-a",
            min_similarity=0.10,
        )
        assert ans_a.grounded is True
        assert "SYNTH-SURV-0104" in ans_a.answer
        assert ans_a.citations[0].document_name == "rental_lease.pdf"
        assert ans_a.citations[0].page == 2

        # Cross-user isolation: user-a cannot retrieve user-b's secret balance
        cross = answer_question(
            db,
            vector_store=store,
            embedder=embedder,
            generator=generator,
            question="What is the secret closing balance?",
            owner_id="user-a",
            min_similarity=0.10,
        )
        assert cross.grounded is False
        assert cross.answer == ABSTENTION_MESSAGE

        # Re-indexing updates content cleanly
        index_document_chunks(
            db,
            vector_store=store,
            embedder=embedder,
            pages=[PageText(1, "Updated monthly rent is INR 28,500.00.", "pymupdf")],
            document_id="doc-a",
            owner_id="user-a",
            document_name="rental_lease.pdf",
            category="Land & Legal / Property",
        )
        db.commit()

        updated_ans = answer_question(
            db,
            vector_store=store,
            embedder=embedder,
            generator=generator,
            question="What is the updated monthly rent?",
            owner_id="user-a",
            min_similarity=0.10,
        )
        assert updated_ans.grounded is True
        assert "28,500.00" in updated_ans.answer

        # Deletion removes vectors from FAISS and prevents retrieval
        removed = remove_document_chunks(
            db, vector_store=store, document_id="doc-a", owner_id="user-a"
        )
        db.commit()
        assert removed >= 1
        after_del = answer_question(
            db,
            vector_store=store,
            embedder=embedder,
            generator=generator,
            question="What is the updated monthly rent?",
            owner_id="user-a",
            min_similarity=0.10,
        )
        assert after_del.grounded is False
        assert after_del.citations == []

    engine.dispose()
