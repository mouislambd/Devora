"""Maintenance schemas."""

from __future__ import annotations

from datetime import datetime
from decimal import Decimal
from enum import Enum

from pydantic import Field, field_validator

from app.schemas.common import ORMModel


class MaintenanceStatusValue(str, Enum):
    SCHEDULED = "scheduled"
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"
    CANCELLED = "cancelled"


def _non_empty(value: str) -> str:
    stripped = value.strip()
    if not stripped:
        raise ValueError("value must not be empty or whitespace")
    return stripped


class MaintenanceCreate(ORMModel):
    asset_id: int = Field(ge=1)
    description: str = Field(min_length=1, max_length=5000)
    maintenance_date: datetime | None = None
    cost: Decimal = Field(default=Decimal("0.00"), ge=Decimal("0"))
    status: MaintenanceStatusValue = MaintenanceStatusValue.SCHEDULED

    _validate_description = field_validator("description")(_non_empty)


class MaintenanceUpdate(ORMModel):
    description: str | None = Field(default=None, min_length=1, max_length=5000)
    maintenance_date: datetime | None = None
    cost: Decimal | None = Field(default=None, ge=Decimal("0"))
    status: MaintenanceStatusValue | None = None

    @field_validator("description")
    @classmethod
    def validate_description(cls, value: str | None) -> str | None:
        if value is None:
            return None
        return _non_empty(value)


class MaintenanceResponse(ORMModel):
    id: int
    asset_id: int
    description: str
    maintenance_date: datetime
    cost: Decimal
    status: str
    created_at: datetime
    updated_at: datetime
