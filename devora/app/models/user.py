"""User model - accounts, credentials, roles for DEVORA authentication."""

from __future__ import annotations

from datetime import datetime

from sqlalchemy import CheckConstraint, DateTime, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base


class UserRole:
    """Roles for role-based access control."""

    ADMIN = "admin"
    USER = "user"

    ALL = (ADMIN, USER)


ROLE_CHECK_CONSTRAINT_NAME = "ck_users_role_valid"


class User(Base):
    __tablename__ = "users"
    __table_args__ = (
        CheckConstraint(
            f"role IN ({', '.join(repr(role) for role in UserRole.ALL)})",
            name=ROLE_CHECK_CONSTRAINT_NAME,
        ),
    )

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    full_name: Mapped[str] = mapped_column(String(100), nullable=False)
    email: Mapped[str] = mapped_column(String(150), unique=True, nullable=False)
    password_hash: Mapped[str] = mapped_column(Text, nullable=False)
    is_active: Mapped[bool | None] = mapped_column(default=True, server_default=func.true(), nullable=True)
    created_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=False), server_default=func.now(), nullable=True
    )
    updated_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=False), server_default=func.now(), onupdate=func.now(), nullable=True
    )
    role: Mapped[str] = mapped_column(
        String(50), nullable=False, default=UserRole.USER, server_default=UserRole.USER
    )

    def __repr__(self) -> str:  # pragma: no cover
        return f"User(id={self.id!r}, email={self.email!r}, role={self.role!r})"
