"""User registration, login, and current-user endpoints."""

from __future__ import annotations

import re

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from backend.app.core.config import Settings, get_settings
from backend.app.core.security import (
    create_access_token,
    get_current_user,
    hash_password,
    verify_password,
)
from backend.app.database.session import get_db
from backend.app.models.user import UserRecord
from backend.app.schemas.auth import (
    AuthTokenResponse,
    UserLoginRequest,
    UserProfile,
    UserRegisterRequest,
)

router = APIRouter(prefix="/api/auth", tags=["auth"])
_EMAIL_FORMAT_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


def _to_profile(user: UserRecord) -> UserProfile:
    return UserProfile(
        id=user.id,
        email=user.email,
        full_name=user.full_name,
        created_at=user.created_at,
    )


@router.post("/register", response_model=AuthTokenResponse, status_code=status.HTTP_201_CREATED)
def register(
    payload: UserRegisterRequest,
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> AuthTokenResponse:
    normalized_email = payload.email.strip().lower()
    if not _EMAIL_FORMAT_RE.match(normalized_email):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid email format.",
        )

    existing = db.scalar(select(UserRecord).where(UserRecord.email == normalized_email))
    if existing is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="An account with this email already exists.",
        )

    user = UserRecord(
        email=normalized_email,
        full_name=payload.full_name.strip(),
        password_hash=hash_password(payload.password),
    )
    db.add(user)
    db.commit()
    db.refresh(user)

    token = create_access_token(user_id=user.id, email=user.email, settings=settings)
    return AuthTokenResponse(access_token=token, user=_to_profile(user))


@router.post("/login", response_model=AuthTokenResponse)
def login(
    payload: UserLoginRequest,
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> AuthTokenResponse:
    normalized_email = payload.email.strip().lower()
    user = db.scalar(select(UserRecord).where(UserRecord.email == normalized_email))
    if user is None or not verify_password(payload.password, user.password_hash):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password.",
        )

    token = create_access_token(user_id=user.id, email=user.email, settings=settings)
    return AuthTokenResponse(access_token=token, user=_to_profile(user))


@router.get("/me", response_model=UserProfile)
def get_me(current_user: UserRecord = Depends(get_current_user)) -> UserProfile:
    return _to_profile(current_user)
