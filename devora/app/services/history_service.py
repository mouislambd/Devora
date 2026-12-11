"""Asset history service."""

from __future__ import annotations

from typing import Any

from sqlalchemy.orm import Session

from app.core.exceptions import NotFoundError
from app.models.history import AssetHistory, HistoryEventType
from app.repositories.asset_repository import AssetRepository
from app.repositories.history_repository import HistoryRepository

__all__ = ["AssetHistory", "HistoryEventType", "HistoryService"]


class HistoryService:
    def __init__(self, db: Session) -> None:
        self.db = db
        self.repo = HistoryRepository(db)
        self.assets = AssetRepository(db)

    def record(
        self,
        asset_id: int,
        event_type: str,
        description: str,
        details: dict[str, Any] | None = None,
    ) -> AssetHistory:
        return self.repo.record(asset_id, event_type, description, details)

    def list_for_asset(self, asset_id: int) -> list[AssetHistory]:
        asset = self.assets.get_by_id(asset_id)
        if asset is None:
            raise NotFoundError(f"Asset with id {asset_id} not found.")
        return self.repo.list_for_asset(asset_id)
