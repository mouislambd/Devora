"""Allocation repository."""

from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.allocation import Allocation, AllocationStatus


class AllocationRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def get_by_id(self, allocation_id: int) -> Allocation | None:
        return self.db.get(Allocation, allocation_id)

    def list(self, *, skip: int = 0, limit: int | None = None) -> list[Allocation]:
        stmt = select(Allocation).order_by(Allocation.id.desc()).offset(skip)
        if limit is not None:
            stmt = stmt.limit(limit)
        return list(self.db.scalars(stmt).all())

    def list_for_asset(self, asset_id: int) -> list[Allocation]:
        stmt = select(Allocation).where(Allocation.asset_id == asset_id).order_by(Allocation.id)
        return list(self.db.scalars(stmt).all())

    def get_active_for_asset(self, asset_id: int) -> Allocation | None:
        stmt = select(Allocation).where(
            Allocation.asset_id == asset_id,
            Allocation.status == AllocationStatus.ACTIVE,
            Allocation.return_date.is_(None),
        )
        return self.db.scalar(stmt)

    def add(self, allocation: Allocation) -> Allocation:
        self.db.add(allocation)
        self.db.flush()
        return allocation
