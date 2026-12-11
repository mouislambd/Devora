"""User administration routes."""

from __future__ import annotations

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.api.dependencies import AdminUser
from app.core.database import get_db
from app.schemas.user import UserResponse, UserRoleUpdate
from app.services.auth_service import AuthService

router = APIRouter(prefix="/users", tags=["Users"])


@router.patch("/{user_id}/role", response_model=UserResponse)
def update_user_role(
    user_id: int,
    payload: UserRoleUpdate,
    current_admin: AdminUser,
    db: Session = Depends(get_db),
) -> UserResponse:
    """Admin-only: set a user's role (``admin`` or ``user``)."""
    service = AuthService(db)
    return UserResponse.model_validate(service.update_role(user_id, payload.role.value))
