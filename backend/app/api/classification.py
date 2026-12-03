"""Authenticated classification inference and model registry routes."""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, status

from backend.app.core.config import Settings, get_settings
from backend.app.core.security import get_current_user
from backend.app.models.user import UserRecord
from backend.app.schemas.document import ClassificationRequest, ClassificationResponse
from backend.app.services.ml_service import classify_document_text, list_model_reports

router = APIRouter(prefix="/api/classification", tags=["classification"])


@router.post("/predict", response_model=ClassificationResponse)
def classify_text(
    payload: ClassificationRequest,
    settings: Settings = Depends(get_settings),
    _current_user: UserRecord = Depends(get_current_user),
) -> ClassificationResponse:
    try:
        result = classify_document_text(
            payload.text,
            settings=settings,
            model_family=payload.model_family,
        )
        return ClassificationResponse(**result)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc
    except FileNotFoundError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail=str(exc)
        ) from exc


@router.get("/models")
def get_models(
    settings: Settings = Depends(get_settings),
    _current_user: UserRecord = Depends(get_current_user),
) -> dict:
    return list_model_reports(settings)
