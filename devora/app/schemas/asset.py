"""Asset schemas."""

from __future__ import annotations

from datetime import datetime
from enum import Enum

from pydantic import Field, field_validator

from app.schemas.common import ORMModel


class AssetAvailability(str, Enum):
    AVAILABLE = "available"
    ALLOCATED = "allocated"
    UNDER_MAINTENANCE = "under_maintenance"
    RETIRED = "retired"


def _non_empty(value: str) -> str:
    stripped = value.strip()
    if not stripped:
        raise ValueError("value must not be empty or whitespace")
    return stripped


class AssetCreate(ORMModel):
    name: str = Field(min_length=1, max_length=200, description="Asset name, e.g. 'Dell Latitude Laptop'")
    asset_tag: str | None = Field(
        default=None,
        min_length=1,
        max_length=100,
        description="Unique asset identifier; generated if omitted",
    )
    description: str | None = Field(default=None, max_length=5000)
    category_id: int | None = Field(default=None, ge=1)
    location_id: int | None = Field(default=None, ge=1)
    condition: str = Field(default="good", min_length=1, max_length=50)

    _validate_name = field_validator("name")(_non_empty)
    _validate_condition = field_validator("condition")(_non_empty)

    @field_validator("asset_tag")
    @classmethod
    def validate_asset_tag(cls, value: str | None) -> str | None:
        if value is None:
            return None
        return _non_empty(value)


class AssetUpdate(ORMModel):
    name: str | None = Field(default=None, min_length=1, max_length=200)
    asset_tag: str | None = Field(default=None, min_length=1, max_length=100)
    description: str | None = Field(default=None, max_length=5000)
    category_id: int | None = Field(default=None, ge=1)
    location_id: int | None = Field(default=None, ge=1)
    condition: str | None = Field(default=None, min_length=1, max_length=50)
    status: AssetAvailability | None = None

    @field_validator("name", "condition", "asset_tag")
    @classmethod
    def validate_optional_non_empty(cls, value: str | None) -> str | None:
        if value is None:
            return None
        return _non_empty(value)


class AssetResponse(ORMModel):
    id: int
    asset_tag: str
    name: str
    description: str | None
    category_id: int | None
    location_id: int | None
    condition: str
    status: str
    created_at: datetime
    updated_at: datetime


class AssetListResponse(ORMModel):
    items: list[AssetResponse]
    total: int
