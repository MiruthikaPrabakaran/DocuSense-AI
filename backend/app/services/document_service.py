"""Document ingestion, private storage, metadata CRUD, and activity services."""

from __future__ import annotations

from pathlib import Path
import uuid

from sqlalchemy import select
from sqlalchemy.orm import Session

from backend.app.core.config import Settings
from backend.app.models.document import ActivityLog, DocumentRecord
from backend.app.schemas.document import (
    ActivityItem,
    DocumentDetail,
    DocumentSummary,
    DocumentUpdateRequest,
)
from backend.app.services.ml_service import classify_document_text
from backend.app.services.rag_service import (
    index_uploaded_document,
    remove_document_from_rag,
)
from document_processing.extractor import compute_expiry_status, extract_metadata
from document_processing.ocr import (
    DocumentExtractionError,
    TesseractUnavailableError,
    extract_document_text,
    validate_upload_bytes,
)
from ml import CATEGORY_TO_ID


def _safe_storage_path(upload_dir: Path, storage_filename: str) -> Path:
    base = upload_dir.resolve()
    target = (base / storage_filename).resolve()
    if base not in target.parents:
        raise ValueError("Invalid document storage path.")
    return target


def to_summary(doc: DocumentRecord) -> DocumentSummary:
    return DocumentSummary(
        id=doc.id,
        filename=doc.filename,
        title=doc.title,
        category=doc.category,
        label_id=doc.label_id,
        confidence=doc.confidence,
        model_version=doc.model_version,
        status=doc.status,
        confirmed_by_user=doc.confirmed_by_user,
        holder_name=doc.holder_name,
        masked_number=doc.masked_number,
        issue_date=doc.issue_date,
        expiry_date=doc.expiry_date,
        issuing_org=doc.issuing_org,
        extra_metadata=doc.extra_metadata or {},
        file_type=doc.file_extension.lstrip(".").upper(),
        file_size_kb=max(1, round(doc.file_size_bytes / 1024)),
        pages=doc.page_count,
        extraction_method=doc.extraction_method,
        preview_excerpt=doc.preview_excerpt,
        upload_date=doc.created_at.date().isoformat(),
        created_at=doc.created_at,
    )


def to_detail(doc: DocumentRecord) -> DocumentDetail:
    summary = to_summary(doc)
    return DocumentDetail(**summary.model_dump(), extracted_text=doc.extracted_text)


def _record_activity(
    db: Session,
    *,
    owner_id: str,
    action: str,
    document_id: str | None,
    document_title: str,
    category: str,
    detail: str,
) -> None:
    db.add(
        ActivityLog(
            owner_id=owner_id,
            action=action,
            document_id=document_id,
            document_title=document_title,
            category=category,
            detail=detail,
        )
    )


def process_and_store_upload(
    db: Session,
    *,
    filename: str,
    content: bytes,
    owner_id: str,
    settings: Settings,
) -> DocumentDetail:
    """Validate upload, extract text, classify, extract metadata, and persist safely."""
    safe_name = Path(filename or "document.txt").name
    ext = validate_upload_bytes(safe_name, content, max_bytes=settings.max_upload_bytes)

    extraction = extract_document_text(
        safe_name, content, tesseract_cmd=settings.tesseract_cmd
    )
    prediction = classify_document_text(
        extraction.full_text, settings=settings, model_family="logistic_regression"
    )
    metadata = extract_metadata(extraction.full_text)

    status = compute_expiry_status(
        metadata["expiry_date"],
        confidence=prediction["confidence"],
        confirmed_by_user=False,
    )

    doc_id = str(uuid.uuid4())
    storage_filename = f"{doc_id}{ext}"
    settings.upload_dir.mkdir(parents=True, exist_ok=True)
    target_path = _safe_storage_path(settings.upload_dir, storage_filename)
    target_path.write_bytes(content)

    title = Path(safe_name).stem.replace("_", " ").replace("-", " ").strip() or safe_name
    excerpt = " ".join(extraction.full_text.split())[:320]

    record = DocumentRecord(
        id=doc_id,
        owner_id=owner_id,
        filename=safe_name,
        title=title[:255],
        file_extension=ext,
        file_size_bytes=len(content),
        storage_filename=storage_filename,
        category=prediction["category"],
        label_id=prediction["label_id"],
        confidence=prediction["confidence"],
        model_version=prediction["model_version"],
        status=status,
        confirmed_by_user=False,
        holder_name=metadata["holder_name"],
        masked_number=metadata["masked_number"],
        issue_date=metadata["issue_date"],
        expiry_date=metadata["expiry_date"],
        issuing_org=None,
        extra_metadata=metadata["extra_metadata"],
        extraction_method=extraction.extraction_method,
        page_count=extraction.page_count,
        extracted_text=extraction.full_text,
        preview_excerpt=excerpt,
    )

    try:
        db.add(record)
        db.flush()
        chunk_count = index_uploaded_document(
            db,
            settings=settings,
            pages=extraction.pages,
            document_id=doc_id,
            owner_id=owner_id,
            document_name=safe_name,
            category=record.category,
        )
        _record_activity(
            db,
            owner_id=owner_id,
            action="Uploaded & Classified",
            document_id=doc_id,
            document_title=record.title,
            category=record.category,
            detail=(
                f"Extracted {record.page_count} page(s) via {record.extraction_method}; "
                f"predicted {record.category} ({round(record.confidence * 100)}%); "
                f"indexed {chunk_count} chunk(s)."
            ),
        )
        db.commit()
        db.refresh(record)
    except Exception:
        db.rollback()
        if target_path.exists():
            target_path.unlink(missing_ok=True)
        raise

    return to_detail(record)


def list_documents(
    db: Session,
    *,
    owner_id: str,
    search: str | None = None,
    category: str | None = None,
    status: str | None = None,
) -> list[DocumentSummary]:
    """Return owner-scoped documents ordered newest first."""
    stmt = (
        select(DocumentRecord)
        .where(DocumentRecord.owner_id == owner_id)
        .order_by(DocumentRecord.created_at.desc())
    )
    if category and category != "All":
        stmt = stmt.where(DocumentRecord.category == category)
    if status and status != "All":
        stmt = stmt.where(DocumentRecord.status == status)

    rows = list(db.scalars(stmt).all())
    if search:
        q = search.strip().lower()
        rows = [
            row
            for row in rows
            if q in row.filename.lower()
            or q in row.title.lower()
            or (row.holder_name and q in row.holder_name.lower())
            or (row.masked_number and q in row.masked_number.lower())
        ]
    return [to_summary(row) for row in rows]


def get_owned_document(db: Session, *, doc_id: str, owner_id: str) -> DocumentRecord | None:
    stmt = select(DocumentRecord).where(
        DocumentRecord.id == doc_id, DocumentRecord.owner_id == owner_id
    )
    return db.scalar(stmt)


def update_document_metadata(
    db: Session,
    *,
    doc: DocumentRecord,
    payload: DocumentUpdateRequest,
) -> DocumentDetail:
    """Update editable smart-card fields and confirm user review."""
    if payload.title is not None:
        doc.title = payload.title.strip()
    if payload.category is not None:
        if payload.category not in CATEGORY_TO_ID:
            raise ValueError(f"Unsupported category '{payload.category}'.")
        doc.category = payload.category
        doc.label_id = CATEGORY_TO_ID[payload.category]
    if payload.holder_name is not None:
        doc.holder_name = payload.holder_name.strip() or None
    if payload.masked_number is not None:
        doc.masked_number = payload.masked_number.strip() or None
    if payload.issue_date is not None:
        doc.issue_date = payload.issue_date.strip() or None
    if payload.expiry_date is not None:
        doc.expiry_date = payload.expiry_date.strip() or None
    if payload.issuing_org is not None:
        doc.issuing_org = payload.issuing_org.strip() or None
    if payload.confirmed_by_user is not None:
        doc.confirmed_by_user = payload.confirmed_by_user

    doc.status = compute_expiry_status(
        doc.expiry_date,
        confidence=doc.confidence,
        confirmed_by_user=doc.confirmed_by_user,
    )

    _record_activity(
        db,
        owner_id=doc.owner_id,
        action="Confirmed by You" if doc.confirmed_by_user else "Updated Metadata",
        document_id=doc.id,
        document_title=doc.title,
        category=doc.category,
        detail="Metadata fields updated by user.",
    )
    db.commit()
    db.refresh(doc)
    return to_detail(doc)


def delete_document(db: Session, *, doc: DocumentRecord, settings: Settings) -> None:
    """Remove database record and private uploaded file."""
    target_path = _safe_storage_path(settings.upload_dir, doc.storage_filename)
    doc_id = doc.id
    doc_title = doc.title
    doc_cat = doc.category
    owner_id = doc.owner_id
    filename = doc.filename

    remove_document_from_rag(
        db,
        settings=settings,
        document_id=doc_id,
        owner_id=owner_id,
    )
    db.delete(doc)
    _record_activity(
        db,
        owner_id=owner_id,
        action="Deleted",
        document_id=doc_id,
        document_title=doc_title,
        category=doc_cat,
        detail=f"Removed {filename} and private stored file.",
    )
    db.commit()
    if target_path.exists():
        target_path.unlink(missing_ok=True)


def list_recent_activity(db: Session, *, owner_id: str, limit: int = 20) -> list[ActivityItem]:
    stmt = (
        select(ActivityLog)
        .where(ActivityLog.owner_id == owner_id)
        .order_by(ActivityLog.created_at.desc())
        .limit(limit)
    )
    rows = list(db.scalars(stmt).all())
    return [
        ActivityItem(
            id=row.id,
            action=row.action,
            document_id=row.document_id,
            document_title=row.document_title,
            category=row.category,
            detail=row.detail,
            timestamp=row.created_at.strftime("%Y-%m-%d %H:%M"),
        )
        for row in rows
    ]


__all__ = [
    "DocumentExtractionError",
    "TesseractUnavailableError",
    "delete_document",
    "get_owned_document",
    "list_documents",
    "list_recent_activity",
    "process_and_store_upload",
    "to_detail",
    "update_document_metadata",
]
