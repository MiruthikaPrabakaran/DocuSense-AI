"""Pydantic request and response schemas for DocuSense AI REST API."""

from __future__ import annotations

from datetime import datetime
from typing import Any

from pydantic import BaseModel, Field


class HealthResponse(BaseModel):
    status: str
    app_name: str
    version: str
    app_mode: str
    database_dialect: str
    tesseract_available: bool
    classifier_loaded: bool
    classifier_version: str | None


class DocumentSummary(BaseModel):
    id: str
    filename: str
    title: str
    category: str
    label_id: int
    confidence: float
    model_version: str
    status: str
    confirmed_by_user: bool
    holder_name: str | None
    masked_number: str | None
    issue_date: str | None
    expiry_date: str | None
    issuing_org: str | None
    extra_metadata: dict[str, Any]
    file_type: str
    file_size_kb: int
    pages: int
    extraction_method: str
    preview_excerpt: str
    upload_date: str
    created_at: datetime


class DocumentDetail(DocumentSummary):
    extracted_text: str


class DocumentUpdateRequest(BaseModel):
    title: str | None = Field(default=None, min_length=1, max_length=255)
    category: str | None = Field(default=None, max_length=64)
    holder_name: str | None = Field(default=None, max_length=128)
    masked_number: str | None = Field(default=None, max_length=64)
    issue_date: str | None = Field(default=None, max_length=32)
    expiry_date: str | None = Field(default=None, max_length=32)
    issuing_org: str | None = Field(default=None, max_length=128)
    confirmed_by_user: bool | None = None


class ClassificationRequest(BaseModel):
    text: str = Field(..., min_length=5, max_length=200000)
    model_family: str = Field(default="logistic_regression")


class ClassificationResponse(BaseModel):
    category: str
    label_id: int
    confidence: float
    probabilities: dict[str, float]
    model_version: str
    latency_ms: float


class ActivityItem(BaseModel):
    id: str
    action: str
    document_id: str | None
    document_title: str
    category: str
    detail: str
    timestamp: str
