"""Dashboard schemas."""

from __future__ import annotations

from app.schemas.common import ORMModel


class CategoryCount(ORMModel):
    category: str
    count: int


class ConditionCount(ORMModel):
    condition: str
    count: int


class DashboardStats(ORMModel):
    total_assets: int
    available_assets: int
    allocated_assets: int
    under_maintenance_assets: int
    assets_by_category: dict[str, int]
    assets_by_condition: dict[str, int]
