"""Maintenance repository."""

from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.maintenance import MaintenanceRecord, MaintenanceStatus


class MaintenanceRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def get_by_id(self, maintenance_id: int) -> MaintenanceRecord | None:
        return self.db.get(MaintenanceRecord, maintenance_id)

    def list(self, *, skip: int = 0, limit: int | None = None) -> list[MaintenanceRecord]:
        stmt = select(MaintenanceRecord).order_by(MaintenanceRecord.id.desc()).offset(skip)
        if limit is not None:
            stmt = stmt.limit(limit)
        return list(self.db.scalars(stmt).all())

    def list_for_asset(self, asset_id: int) -> list[MaintenanceRecord]:
        stmt = (
            select(MaintenanceRecord)
            .where(MaintenanceRecord.asset_id == asset_id)
            .order_by(MaintenanceRecord.maintenance_date.desc(), MaintenanceRecord.id.desc())
        )
        return list(self.db.scalars(stmt).all())

    def has_open_maintenance(self, asset_id: int, exclude_id: int | None = None) -> bool:
        stmt = select(MaintenanceRecord.id).where(
            MaintenanceRecord.asset_id == asset_id,
            MaintenanceRecord.status.in_(MaintenanceStatus.OPEN),
        )
        if exclude_id is not None:
            stmt = stmt.where(MaintenanceRecord.id != exclude_id)
        return self.db.scalar(stmt.limit(1)) is not None

    def add(self, record: MaintenanceRecord) -> MaintenanceRecord:
        self.db.add(record)
        self.db.flush()
        return record
