"""Allocation schemas."""

from __future__ import annotations

from datetime import datetime
from enum import Enum

from pydantic import Field, field_validator

from app.schemas.common import ORMModel


class RecipientTypeValue(str, Enum):
    PERSON = "person"
    DEPARTMENT = "department"


class AllocationStatusValue(str, Enum):
    ACTIVE = "active"
    RETURNED = "returned"


def _non_empty(value: str) -> str:
    stripped = value.strip()
    if not stripped:
        raise ValueError("value must not be empty or whitespace")
    return stripped


class AllocationCreate(ORMModel):
    asset_id: int = Field(ge=1)
    allocated_to: str = Field(min_length=1, max_length=200, description="Person or department name")
    recipient_type: RecipientTypeValue = RecipientTypeValue.PERSON
    allocation_date: datetime | None = None
    notes: str | None = Field(default=None, max_length=500)

    _validate_allocated_to = field_validator("allocated_to")(_non_empty)


class AllocationReturn(ORMModel):
    return_date: datetime | None = None


class AllocationResponse(ORMModel):
    id: int
    asset_id: int
    allocated_to: str
    recipient_type: str
    allocation_date: datetime
    return_date: datetime | None
    status: str
    notes: str | None
    created_at: datetime
    updated_at: datetime
