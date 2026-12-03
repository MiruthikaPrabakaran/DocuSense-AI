"""End-to-end API, JWT auth, cross-user isolation, RAG, and CRUD tests."""

from __future__ import annotations

from pathlib import Path

from fastapi.testclient import TestClient
import numpy as np
import pymupdf
import pytest
from sqlalchemy.orm import sessionmaker

from backend.app.core.config import Settings, get_settings
from backend.app.database.session import Base, create_db_engine, get_db
from backend.app.main import create_app
from backend.app.services import rag_service
from rag.generator import ExtractiveFallbackGenerator
from rag.retriever import FaissVectorStore


class _DeterministicTestEmbedder:
    """Fast deterministic keyword-hashed embedder for offline API E2E tests."""

    dimension = 32

    def embed_texts(self, texts: list[str]) -> np.ndarray:
        vecs = np.zeros((len(texts), self.dimension), dtype=np.float32)
        for row_idx, text in enumerate(texts):
            for tok in text.lower().split():
                bucket = sum(ord(ch) for ch in tok) % self.dimension
                vecs[row_idx, bucket] += 1.0
            norm = float(np.linalg.norm(vecs[row_idx]))
            if norm > 0:
                vecs[row_idx] /= norm
            else:
                vecs[row_idx, 0] = 1.0
        return vecs


def _make_pdf_bytes(text: str) -> bytes:
    doc = pymupdf.open()
    page = doc.new_page()
    page.insert_text((72, 72), text)
    raw = doc.tobytes()
    doc.close()
    return raw


@pytest.fixture()
def api_client(tmp_path: Path, monkeypatch):
    db_path = tmp_path / "test_docusense.db"
    upload_dir = tmp_path / "uploads"
    faiss_path = tmp_path / "vector_indexes" / "docusense.faiss"

    engine = create_db_engine(f"sqlite:///{db_path}")
    Base.metadata.create_all(bind=engine)
    TestingSession = sessionmaker(
        bind=engine, autoflush=False, autocommit=False, expire_on_commit=False
    )

    test_settings = Settings(
        database_url=f"sqlite:///{db_path}",
        upload_dir=upload_dir,
        faiss_index_path=faiss_path,
        models_dir=Path("models"),
        results_dir=Path("results"),
        jwt_secret_key="test-only-jwt-secret-key-with-32-plus-bytes",
        rag_min_similarity=0.10,
    )

    test_embedder = _DeterministicTestEmbedder()
    test_store = FaissVectorStore(faiss_path, dimension=test_embedder.dimension)
    test_generator = ExtractiveFallbackGenerator()

    monkeypatch.setattr(rag_service, "_cached_embedder", lambda _name: test_embedder)
    monkeypatch.setattr(rag_service, "_cached_vector_store", lambda _p, _d: test_store)
    monkeypatch.setattr(rag_service, "_cached_generator", lambda _name: test_generator)

    app = create_app()

    def override_db():
        db = TestingSession()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = override_db
    app.dependency_overrides[get_settings] = lambda: test_settings

    with TestClient(app) as client:
        yield client, upload_dir, test_store

    app.dependency_overrides.clear()
    engine.dispose()


def _register_and_headers(client: TestClient, email: str, name: str) -> dict[str, str]:
    resp = client.post(
        "/api/auth/register",
        json={"email": email, "full_name": name, "password": "StrongPassword123"},
    )
    assert resp.status_code == 201, resp.text
    token = resp.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


def test_unauthenticated_requests_are_rejected(api_client) -> None:
    client, _, _ = api_client

    assert client.get("/api/health").status_code == 200
    assert client.get("/api/documents").status_code == 401
    assert client.get("/api/activity").status_code == 401
    assert client.post("/api/rag/ask", json={"question": "test"}).status_code == 401
    assert (
        client.post(
            "/api/classification/predict",
            json={"text": "bank statement"},
        ).status_code
        == 401
    )


def test_full_e2e_workflow_and_cross_user_isolation(api_client) -> None:
    client, upload_dir, test_store = api_client

    headers_a = _register_and_headers(client, "alice@example.invalid", "Alice User")
    headers_b = _register_and_headers(client, "bob@example.invalid", "Bob User")

    pdf_bytes = _make_pdf_bytes(
        "AURELIA NATIONAL BANK — MONTHLY SAVINGS ACCOUNT STATEMENT\n"
        "Account Holder: Aarav Deshmukh\n"
        "Account No: XXXX-XXXX-XXXX | IFSC: SYNTH0000000\n"
        "Statement Date: 30/11/2026\n"
        "Closing Balance: INR 1,18,450.00"
    )

    upload_resp = client.post(
        "/api/documents/upload",
        headers=headers_a,
        files={"file": ("Aurelia_Statement.pdf", pdf_bytes, "application/pdf")},
    )
    assert upload_resp.status_code == 201, upload_resp.text
    created = upload_resp.json()
    doc_id = created["id"]
    assert created["category"] == "Banking & Finance"
    assert created["extraction_method"] == "pymupdf"
    assert test_store.total_vectors >= 1

    # User A can confirm metadata, download private file, and ask grounded RAG question
    patch_resp = client.patch(
        f"/api/documents/{doc_id}",
        headers=headers_a,
        json={"title": "Confirmed Bank Statement", "confirmed_by_user": True},
    )
    assert patch_resp.status_code == 200
    assert patch_resp.json()["confirmed_by_user"] is True

    file_resp = client.get(f"/api/documents/{doc_id}/file", headers=headers_a)
    assert file_resp.status_code == 200
    assert file_resp.content == pdf_bytes

    rag_resp = client.post(
        "/api/rag/ask",
        headers=headers_a,
        json={"question": "What is the closing balance and IFSC in the bank statement?"},
    )
    assert rag_resp.status_code == 200, rag_resp.text
    rag_body = rag_resp.json()
    assert rag_body["grounded"] is True
    assert "1,18,450.00" in rag_body["answer"] or "SYNTH0000000" in rag_body["answer"]
    assert rag_body["citations"][0]["document_name"] == "Aurelia_Statement.pdf"
    assert rag_body["citations"][0]["page"] == 1

    # Unsupported question triggers explicit abstention
    unsup_resp = client.post(
        "/api/rag/ask",
        headers=headers_a,
        json={"question": "What is my passport visa stamp expiration number?"},
    )
    assert unsup_resp.status_code == 200
    assert unsup_resp.json()["grounded"] is False
    assert unsup_resp.json()["citations"] == []

    # Cross-user isolation: User B cannot list, read, download, patch, delete, or query User A's doc
    assert client.get("/api/documents", headers=headers_b).json() == []
    assert client.get(f"/api/documents/{doc_id}", headers=headers_b).status_code == 404
    assert client.get(f"/api/documents/{doc_id}/file", headers=headers_b).status_code == 404
    assert (
        client.patch(
            f"/api/documents/{doc_id}",
            headers=headers_b,
            json={"title": "Hijacked"},
        ).status_code
        == 404
    )
    assert client.delete(f"/api/documents/{doc_id}", headers=headers_b).status_code == 404
    assert (
        client.post(
            "/api/rag/ask",
            headers=headers_b,
            json={"question": "What is the closing balance?", "document_id": doc_id},
        ).status_code
        == 404
    )
    bob_vault_rag = client.post(
        "/api/rag/ask",
        headers=headers_b,
        json={"question": "What is the closing balance and IFSC?"},
    )
    assert bob_vault_rag.status_code == 200
    assert bob_vault_rag.json()["grounded"] is False
    assert bob_vault_rag.json()["citations"] == []

    # User A deletes document -> DB, disk file, and FAISS index stay synchronized
    del_resp = client.delete(f"/api/documents/{doc_id}", headers=headers_a)
    assert del_resp.status_code == 204
    assert list(upload_dir.iterdir()) == []
    assert test_store.total_vectors == 0
