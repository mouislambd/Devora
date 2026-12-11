"""User / authentication schemas."""

from __future__ import annotations

from datetime import datetime
from enum import Enum

from pydantic import EmailStr, Field, field_validator

from app.models.user import UserRole
from app.schemas.common import ORMModel

PASSWORD_MIN_LENGTH = 8
PASSWORD_MAX_LENGTH = 72

FULL_NAME_MAX_LENGTH = 100
EMAIL_MAX_LENGTH = 150


class UserRoleValue(str, Enum):
    ADMIN = UserRole.ADMIN
    USER = UserRole.USER


def _non_empty(value: str) -> str:
    stripped = value.strip()
    if not stripped:
        raise ValueError("value must not be empty or whitespace")
    return stripped


class UserRegister(ORMModel):
    full_name: str = Field(min_length=1, max_length=FULL_NAME_MAX_LENGTH)
    email: EmailStr = Field(max_length=EMAIL_MAX_LENGTH)
    password: str = Field(min_length=PASSWORD_MIN_LENGTH, max_length=PASSWORD_MAX_LENGTH)

    _validate_full_name = field_validator("full_name")(_non_empty)

    @field_validator("password")
    @classmethod
    def validate_password_byte_length(cls, value: str) -> str:
        if len(value.encode("utf-8")) > PASSWORD_MAX_LENGTH:
            raise ValueError(f"password must not exceed {PASSWORD_MAX_LENGTH} bytes")
        return value


class UserLogin(ORMModel):
    email: EmailStr = Field(max_length=EMAIL_MAX_LENGTH)
    password: str = Field(min_length=1, max_length=PASSWORD_MAX_LENGTH)


class UserResponse(ORMModel):
    id: int
    full_name: str
    email: str
    role: str
    is_active: bool | None
    created_at: datetime | None
    updated_at: datetime | None


class Token(ORMModel):
    access_token: str
    token_type: str = "bearer"
    expires_in: int


class TokenPayload(ORMModel):
    sub: str
    role: str | None = None
    exp: int | None = None


class UserRoleUpdate(ORMModel):
    role: UserRoleValue
