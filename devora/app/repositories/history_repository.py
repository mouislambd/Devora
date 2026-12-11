"""Asset history repository."""

from __future__ import annotations

from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.history import AssetHistory


class HistoryRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def list_for_asset(self, asset_id: int) -> list[AssetHistory]:
        stmt = (
            select(AssetHistory)
            .where(AssetHistory.asset_id == asset_id)
            .order_by(AssetHistory.created_at.asc(), AssetHistory.id.asc())
        )
        return list(self.db.scalars(stmt).all())

    def record(
        self,
        asset_id: int,
        event_type: str,
        description: str,
        details: dict[str, Any] | None = None,
    ) -> AssetHistory:
        entry = AssetHistory(
            asset_id=asset_id,
            event_type=event_type,
            description=description,
            details=details,
        )
        self.db.add(entry)
        self.db.flush()
        return entry
