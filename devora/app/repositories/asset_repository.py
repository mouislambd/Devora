"""Asset repository."""

from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.asset import Asset


class AssetRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def get_by_id(self, asset_id: int) -> Asset | None:
        return self.db.get(Asset, asset_id)

    def get_by_asset_tag(self, asset_tag: str) -> Asset | None:
        stmt = select(Asset).where(Asset.asset_tag == asset_tag)
        return self.db.scalar(stmt)

    def get_by_asset_tag_excluding(self, asset_tag: str, asset_id: int) -> Asset | None:
        stmt = select(Asset).where(Asset.asset_tag == asset_tag, Asset.id != asset_id)
        return self.db.scalar(stmt)

    def list(self, *, skip: int = 0, limit: int | None = None) -> list[Asset]:
        stmt = select(Asset).order_by(Asset.id).offset(skip)
        if limit is not None:
            stmt = stmt.limit(limit)
        return list(self.db.scalars(stmt).all())

    def list_by_location(self, location_id: int) -> list[Asset]:
        stmt = select(Asset).where(Asset.location_id == location_id).order_by(Asset.id)
        return list(self.db.scalars(stmt).all())

    def list_by_category(self, category_id: int) -> list[Asset]:
        stmt = select(Asset).where(Asset.category_id == category_id).order_by(Asset.id)
        return list(self.db.scalars(stmt).all())

    def add(self, asset: Asset) -> Asset:
        self.db.add(asset)
        self.db.flush()
        return asset

    def delete(self, asset: Asset) -> None:
        self.db.delete(asset)
        self.db.flush()
