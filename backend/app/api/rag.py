"""Authenticated Ask My Documents (RAG) API routes."""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from backend.app.core.config import Settings, get_settings
from backend.app.core.security import get_current_user
from backend.app.database.session import get_db
from backend.app.models.user import UserRecord
from backend.app.schemas.rag import RagAskRequest, RagAskResponse
from backend.app.services.document_service import get_owned_document
from backend.app.services.rag_service import ask_user_documents

router = APIRouter(prefix="/api/rag", tags=["rag"])


@router.post("/ask", response_model=RagAskResponse)
def ask_documents(
    payload: RagAskRequest,
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
    current_user: UserRecord = Depends(get_current_user),
) -> RagAskResponse:
    if payload.document_id:
        owned = get_owned_document(
            db, doc_id=payload.document_id, owner_id=current_user.id
        )
        if not owned:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Document not found.",
            )

    return ask_user_documents(
        db,
        settings=settings,
        question=payload.question,
        owner_id=current_user.id,
        document_id=payload.document_id,
        top_k=payload.top_k,
    )
