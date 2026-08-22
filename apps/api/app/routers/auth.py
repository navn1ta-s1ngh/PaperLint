"""Auth router: JWT access + refresh rotation, httpOnly cookies,
self-implemented (spec §11, ``docs/API_CONTRACT.md``).
"""

from __future__ import annotations

from fastapi import APIRouter, Depends, Request, Response, status
from sqlalchemy.orm import Session

from app.core import security
from app.core.config import get_settings
from app.core.db import get_db
from app.core.deps import get_current_user
from app.core.errors import conflict, unauthenticated, validation_error
from app.models.user import User
from app.schemas.auth import LoginRequest, RegisterRequest
from app.schemas.user import UserPublic, UserRead
from app.services import auth as auth_service

router = APIRouter(prefix="/auth", tags=["auth"])


@router.post("/register", status_code=status.HTTP_201_CREATED, response_model=UserRead)
def register(payload: RegisterRequest, db: Session = Depends(get_db)) -> User:
    existing = db.query(User).filter(User.email == payload.email).first()
    if existing is not None:
        raise conflict("email is already registered")

    user = User(email=payload.email, password_hash=security.hash_password(payload.password))
    db.add(user)
    db.commit()
    db.refresh(user)
    return user


@router.post("/login", response_model=UserPublic)
def login(payload: LoginRequest, response: Response, db: Session = Depends(get_db)) -> User:
    user = db.query(User).filter(User.email == payload.email).first()
    # Deliberately the same error whether the email doesn't exist or the
    # password is wrong (spec: docs/API_CONTRACT.md `POST /auth/login`).
    if user is None or not security.verify_password(payload.password, user.password_hash):
        raise validation_error("invalid email or password")

    access_token, refresh_token = auth_service.issue_token_pair(db, user)
    db.commit()
    auth_service.set_auth_cookies(response, access_token, refresh_token)
    return user


@router.post("/refresh", response_model=UserPublic)
def refresh(request: Request, response: Response, db: Session = Depends(get_db)) -> User:
    settings = get_settings()
    raw_token = request.cookies.get(settings.refresh_cookie_name)
    if not raw_token:
        raise unauthenticated("missing refresh token")

    user, access_token, refresh_token = auth_service.rotate_refresh_token(db, raw_token)
    auth_service.set_auth_cookies(response, access_token, refresh_token)
    return user


@router.post("/logout", status_code=status.HTTP_204_NO_CONTENT)
def logout(
    request: Request,
    response: Response,
    db: Session = Depends(get_db),
    _current_user: User = Depends(get_current_user),
) -> None:
    settings = get_settings()
    raw_token = request.cookies.get(settings.refresh_cookie_name)
    if raw_token:
        auth_service.revoke_refresh_token(db, raw_token)
    auth_service.clear_auth_cookies(response)
