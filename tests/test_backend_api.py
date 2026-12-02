"""End-to-end API, DB CRUD, file privacy, and ownership tests for FastAPI backend."""

from __future__ import annotations

from pathlib import Path

from fastapi.testclient import TestClient
import pymupdf
import pytest

from backend.app.core.config import Settings, get_settings
from backend.app.database.session import Base, create_db_engine, get_db
from backend.app.main import create_app
from backend.app.models.document import DocumentRecord
from sqlalchemy.orm import sessionmaker


def _make_pdf_bytes(text: str) -> bytes:
    doc = pymupdf.open()
    page = doc.new_page()
    page.insert_text((72, 72), text)
    raw = doc.tobytes()
    doc.close()
    return raw


@pytest.fixture()
def api_client(tmp_path: Path):
    db_path = tmp_path / "test_docusense.db"
    upload_dir = tmp_path / "uploads"
    engine = create_db_engine(f"sqlite:///{db_path}")
    Base.metadata.create_all(bind=engine)
    TestingSession = sessionmaker(bind=engine, autoflush=False, autocommit=False, expire_on_commit=False)

    test_settings = Settings(
        database_url=f"sqlite:///{db_path}",
        upload_dir=upload_dir,
        models_dir=Path("models"),
        results_dir=Path("results"),
        default_owner_id="local-dev",
    )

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
        yield client, TestingSession, upload_dir

    app.dependency_overrides.clear()
    engine.dispose()


def test_health_and_classification_endpoints(api_client) -> None:
    client, _, _ = api_client

    health = client.get("/api/health")
    assert health.status_code == 200
    body = health.json()
    assert body["status"] == "ok"
    assert body["app_mode"] == "local_single_user"
    assert body["classifier_loaded"] is True

    pred = client.post(
        "/api/classification/predict",
        json={
            "text": "Aurelia National Bank monthly statement IFSC SYNTH0000000 account XXXX-XXXX-XXXX",
            "model_family": "logistic_regression",
        },
    )
    assert pred.status_code == 200
    assert pred.json()["category"] == "Banking & Finance"


def test_upload_extract_classify_confirm_download_and_delete_workflow(api_client) -> None:
    client, TestingSession, upload_dir = api_client

    pdf_bytes = _make_pdf_bytes(
        "AURELIA NATIONAL BANK — MONTHLY SAVINGS ACCOUNT STATEMENT\n"
        "Account Holder: Aarav Deshmukh\n"
        "Account No: XXXX-XXXX-XXXX | IFSC: SYNTH0000000\n"
        "Statement Date: 30/11/2026\n"
        "Closing Balance: INR 1,18,450.00"
    )

    resp = client.post(
        "/api/documents/upload",
        files={"file": ("Aurelia_Statement.pdf", pdf_bytes, "application/pdf")},
    )
    assert resp.status_code == 201, resp.text
    created = resp.json()
    doc_id = created["id"]
    assert created["category"] == "Banking & Finance"
    assert created["extraction_method"] == "pymupdf"
    assert created["holder_name"] == "Aarav Deshmukh"
    assert created["extra_metadata"]["ifscCode"] == "SYNTH0000000"
    assert created["confirmed_by_user"] is False

    # Private file stored outside frontend/
    stored_files = list(upload_dir.iterdir())
    assert len(stored_files) == 1
    assert stored_files[0].name == f"{doc_id}.pdf"

    # List & Detail
    listed = client.get("/api/documents")
    assert listed.status_code == 200
    assert len(listed.json()) == 1

    detail = client.get(f"/api/documents/{doc_id}")
    assert detail.status_code == 200
    assert "Closing Balance" in detail.json()["extracted_text"]

    # Private file endpoint
    file_resp = client.get(f"/api/documents/{doc_id}/file")
    assert file_resp.status_code == 200
    assert file_resp.content == pdf_bytes

    # Confirm & update metadata
    patch_resp = client.patch(
        f"/api/documents/{doc_id}",
        json={"title": "Confirmed Bank Statement", "confirmed_by_user": True},
    )
    assert patch_resp.status_code == 200
    assert patch_resp.json()["confirmed_by_user"] is True
    assert patch_resp.json()["status"] == "Valid"

    # Activity log captured upload + confirmation
    act = client.get("/api/activity")
    assert act.status_code == 200
    assert len(act.json()) >= 2

    # Ownership enforcement: record belonging to another owner is invisible
    with TestingSession() as db:
        db.add(
            DocumentRecord(
                id="foreign-doc-id",
                owner_id="another-user",
                filename="secret.txt",
                title="Foreign Secret",
                file_extension=".txt",
                file_size_bytes=12,
                storage_filename="foreign.txt",
                category="Personal Documents",
                label_id=3,
                confidence=0.9,
                model_version="test",
                status="Stored",
                confirmed_by_user=False,
                extra_metadata={},
                extraction_method="plain_text",
                page_count=1,
                extracted_text="private",
                preview_excerpt="private",
            )
        )
        db.commit()

    assert client.get("/api/documents/foreign-doc-id").status_code == 404
    assert client.delete("/api/documents/foreign-doc-id").status_code == 404

    # Delete owned document removes both DB row and stored file
    del_resp = client.delete(f"/api/documents/{doc_id}")
    assert del_resp.status_code == 204
    assert client.get(f"/api/documents/{doc_id}").status_code == 404
    assert list(upload_dir.iterdir()) == []


def test_upload_rejects_invalid_extension(api_client) -> None:
    client, _, _ = api_client
    resp = client.post(
        "/api/documents/upload",
        files={"file": ("script.exe", b"MZ...", "application/octet-stream")},
    )
    assert resp.status_code == 400
