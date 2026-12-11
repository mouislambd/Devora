"""Authentication and user-role service."""

from __future__ import annotations

from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.exceptions import ConflictError, NotFoundError, UnauthorizedError
from app.core.security import hash_password, verify_password
from app.models.user import User, UserRole
from app.repositories.user_repository import UserRepository
from app.schemas.user import UserRegister


class AuthService:
    def __init__(self, db: Session) -> None:
        self.db = db
        self.repo = UserRepository(db)

    def register(self, payload: UserRegister) -> User:
        email = payload.email.strip()
        full_name = payload.full_name.strip()

        if self.repo.get_by_email(email) is not None:
            raise ConflictError("A user with this email already exists.")

        user = User(
            full_name=full_name,
            email=email,
            password_hash=hash_password(payload.password),
            is_active=True,
            role=UserRole.USER,
        )
        self.repo.add(user)
        try:
            self.db.commit()
        except IntegrityError as exc:
            self.db.rollback()
            raise ConflictError("A user with this email already exists.") from exc
        self.db.refresh(user)
        return user

    def authenticate(self, *, email: str, password: str) -> User:
        normalized_email = email.strip()
        user = self.repo.get_by_email(normalized_email)
        if user is None or not verify_password(password, user.password_hash):
            raise UnauthorizedError("Incorrect email or password.")
        if not user.is_active:
            raise UnauthorizedError("Could not validate credentials.")
        return user

    def get_user(self, user_id: int) -> User:
        user = self.repo.get_by_id(user_id)
        if user is None:
            raise NotFoundError(f"User with id {user_id} not found.")
        return user

    def list_users(self, *, skip: int = 0, limit: int | None = None) -> list[User]:
        return self.repo.list(skip=skip, limit=limit)

    def update_role(self, user_id: int, role: str) -> User:
        if role not in UserRole.ALL:
            raise ValueError(f"role must be one of {UserRole.ALL}")
        user = self.get_user(user_id)
        if user.role != role:
            user.role = role
            self.db.commit()
            self.db.refresh(user)
        return user
