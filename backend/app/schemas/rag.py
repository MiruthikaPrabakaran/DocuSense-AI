"""Pydantic schemas for Ask My Documents (RAG) API."""

from __future__ import annotations

from pydantic import BaseModel, Field


class RagAskRequest(BaseModel):
    question: str = Field(..., min_length=3, max_length=1000)
    document_id: str | None = Field(default=None, max_length=36)
    top_k: int = Field(default=4, ge=1, le=10)


class RagCitationResponse(BaseModel):
    document_id: str
    document_name: str
    page: int
    snippet: str
    score: float


class RagAskResponse(BaseModel):
    grounded: bool
    answer: str
    citations: list[RagCitationResponse]
    model_name: str
