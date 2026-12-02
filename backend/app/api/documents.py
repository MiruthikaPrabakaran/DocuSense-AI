"""Document upload, vault listing, metadata review, download, and delete routes."""

from __future__ import annotations

from pathlib import Path

from fastapi import APIRouter, Depends, File, HTTPException, Query, UploadFile, status
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session

from backend.app.core.config import Settings, get_settings
from backend.app.database.session import get_db
from backend.app.schemas.document import (
    ActivityItem,
    DocumentDetail,
    DocumentSummary,
    DocumentUpdateRequest,
)
from backend.app.services.document_service import (
    DocumentExtractionError,
    TesseractUnavailableError,
    _safe_storage_path,
    delete_document,
    get_owned_document,
    list_documents,
    list_recent_activity,
    process_and_store_upload,
    to_detail,
    update_document_metadata,
)

router = APIRouter(prefix="/api", tags=["documents"])


@router.post("/documents/upload", response_model=DocumentDetail, status_code=status.HTTP_201_CREATED)
async def upload_document(
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> DocumentDetail:
    content = await file.read()
    try:
        return process_and_store_upload(
            db,
            filename=file.filename or "upload.txt",
            content=content,
            owner_id=settings.default_owner_id,
            settings=settings,
        )
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc
    except TesseractUnavailableError as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc)
        ) from exc
    except DocumentExtractionError as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc)
        ) from exc
    except FileNotFoundError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail=str(exc)
        ) from exc


@router.get("/documents", response_model=list[DocumentSummary])
def get_documents(
    search: str | None = Query(default=None),
    category: str | None = Query(default=None),
    status_filter: str | None = Query(default=None, alias="status"),
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> list[DocumentSummary]:
    return list_documents(
        db,
        owner_id=settings.default_owner_id,
        search=search,
        category=category,
        status=status_filter,
    )


@router.get("/documents/{doc_id}", response_model=DocumentDetail)
def get_document_detail(
    doc_id: str,
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> DocumentDetail:
    doc = get_owned_document(db, doc_id=doc_id, owner_id=settings.default_owner_id)
    if not doc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Document not found.")
    return to_detail(doc)


@router.patch("/documents/{doc_id}", response_model=DocumentDetail)
def patch_document_metadata(
    doc_id: str,
    payload: DocumentUpdateRequest,
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> DocumentDetail:
    doc = get_owned_document(db, doc_id=doc_id, owner_id=settings.default_owner_id)
    if not doc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Document not found.")
    try:
        return update_document_metadata(db, doc=doc, payload=payload)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc


@router.delete("/documents/{doc_id}", status_code=status.HTTP_204_NO_CONTENT)
def remove_document(
    doc_id: str,
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> None:
    doc = get_owned_document(db, doc_id=doc_id, owner_id=settings.default_owner_id)
    if not doc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Document not found.")
    delete_document(db, doc=doc, settings=settings)


@router.get("/documents/{doc_id}/file")
def download_private_document_file(
    doc_id: str,
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> FileResponse:
    doc = get_owned_document(db, doc_id=doc_id, owner_id=settings.default_owner_id)
    if not doc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Document not found.")

    target = _safe_storage_path(settings.upload_dir, doc.storage_filename)
    if not Path(target).exists():
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Stored file not found on disk."
        )
    return FileResponse(path=target, filename=doc.filename)


@router.get("/activity", response_model=list[ActivityItem])
def get_activity(
    limit: int = Query(default=20, ge=1, le=100),
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> list[ActivityItem]:
    return list_recent_activity(db, owner_id=settings.default_owner_id, limit=limit)
