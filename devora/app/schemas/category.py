"""Category schemas."""

from __future__ import annotations

from datetime import datetime

from pydantic import Field, field_validator

from app.schemas.common import ORMModel


def _non_empty(value: str) -> str:
    stripped = value.strip()
    if not stripped:
        raise ValueError("value must not be empty or whitespace")
    return stripped


class CategoryCreate(ORMModel):
    name: str = Field(min_length=1, max_length=100)
    description: str | None = Field(default=None, max_length=5000)

    _validate_name = field_validator("name")(_non_empty)


class CategoryUpdate(ORMModel):
    name: str | None = Field(default=None, min_length=1, max_length=100)
    description: str | None = Field(default=None, max_length=5000)

    @field_validator("name")
    @classmethod
    def validate_name(cls, value: str | None) -> str | None:
        if value is None:
            return None
        return _non_empty(value)


class CategoryResponse(ORMModel):
    id: int
    name: str
    description: str | None
    created_at: datetime
    updated_at: datetime
