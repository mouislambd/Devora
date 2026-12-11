"""Authentication routes."""

from __future__ import annotations

from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.api.dependencies import AuthenticatedUser
from app.core.config import get_settings
from app.core.database import get_db
from app.core.security import create_access_token
from app.models.user import User
from app.schemas.user import Token, UserLogin, UserRegister, UserResponse
from app.services.auth_service import AuthService

router = APIRouter(prefix="/auth", tags=["Authentication"])


@router.post("/register", response_model=UserResponse, status_code=status.HTTP_201_CREATED)
def register(payload: UserRegister, db: Session = Depends(get_db)) -> UserResponse:
    """Register a new user account (role ``user``); passwords are stored hashed."""
    service = AuthService(db)
    return UserResponse.model_validate(service.register(payload))


@router.post("/login", response_model=Token)
def login(payload: UserLogin, db: Session = Depends(get_db)) -> Token:
    """Verify email + password and return a short-lived JWT Bearer access token."""
    service = AuthService(db)
    user = service.authenticate(email=payload.email, password=payload.password)
    return _token_for_user(user)


@router.get("/me", response_model=UserResponse)
def read_current_user(current_user: AuthenticatedUser) -> UserResponse:
    """Return the currently authenticated user."""
    return UserResponse.model_validate(current_user)


def _token_for_user(user: User) -> Token:
    settings = get_settings()
    access_token = create_access_token(subject=str(user.id), role=user.role)
    return Token(
        access_token=access_token,
        token_type="bearer",
        expires_in=settings.access_token_expire_minutes * 60,
    )
