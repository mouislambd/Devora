"""Dashboard service - aggregate statistics over assets."""

from __future__ import annotations

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models.asset import Asset, AssetStatus
from app.models.category import Category
from app.schemas.dashboard import DashboardStats


class DashboardService:
    def __init__(self, db: Session) -> None:
        self.db = db

    def get_stats(self) -> DashboardStats:
        total_assets = self.db.scalar(select(func.count(Asset.id))) or 0
        available_assets = self._count_status(AssetStatus.AVAILABLE)
        allocated_assets = self._count_status(AssetStatus.ALLOCATED)
        under_maintenance_assets = self._count_status(AssetStatus.UNDER_MAINTENANCE)

        assets_by_category = self._grouped_by_category()
        assets_by_condition = self._grouped_by_condition()

        return DashboardStats(
            total_assets=total_assets,
            available_assets=available_assets,
            allocated_assets=allocated_assets,
            under_maintenance_assets=under_maintenance_assets,
            assets_by_category=assets_by_category,
            assets_by_condition=assets_by_condition,
        )

    def _count_status(self, status: str) -> int:
        stmt = select(func.count(Asset.id)).where(Asset.status == status)
        return self.db.scalar(stmt) or 0

    def _grouped_by_category(self) -> dict[str, int]:
        category_name = func.coalesce(Category.name, "Uncategorized")
        stmt = (
            select(category_name, func.count(Asset.id))
            .select_from(Asset)
            .outerjoin(Category, Asset.category_id == Category.id)
            .group_by(category_name)
            .order_by(category_name)
        )
        rows = self.db.execute(stmt).all()
        return {str(name): int(count) for name, count in rows}

    def _grouped_by_condition(self) -> dict[str, int]:
        stmt = select(Asset.condition, func.count(Asset.id)).group_by(Asset.condition).order_by(Asset.condition)
        rows = self.db.execute(stmt).all()
        return {str(condition): int(count) for condition, count in rows}
