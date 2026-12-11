"""Maintenance service - maintenance records, repair status, costs, history."""

from __future__ import annotations

from datetime import datetime, timezone
from decimal import Decimal

from sqlalchemy.orm import Session

from app.core.exceptions import BusinessRuleError, NotFoundError
from app.models.asset import Asset, AssetStatus
from app.models.history import HistoryEventType
from app.models.maintenance import MaintenanceRecord, MaintenanceStatus
from app.repositories.asset_repository import AssetRepository
from app.repositories.history_repository import HistoryRepository
from app.repositories.maintenance_repository import MaintenanceRepository
from app.schemas.maintenance import MaintenanceCreate, MaintenanceUpdate


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


class MaintenanceService:
    def __init__(self, db: Session) -> None:
        self.db = db
        self.repo = MaintenanceRepository(db)
        self.assets = AssetRepository(db)
        self.history = HistoryRepository(db)

    # ------------------------------------------------------------------
    def create_maintenance(self, payload: MaintenanceCreate) -> MaintenanceRecord:
        asset = self._get_asset(payload.asset_id)

        status = payload.status.value
        record = MaintenanceRecord(
            asset_id=asset.id,
            description=payload.description.strip(),
            maintenance_date=payload.maintenance_date or _utcnow(),
            cost=payload.cost if payload.cost is not None else Decimal("0.00"),
            status=status,
        )
        self.repo.add(record)

        if status in MaintenanceStatus.OPEN and asset.status == AssetStatus.AVAILABLE:
            asset.status = AssetStatus.UNDER_MAINTENANCE

        self._log_maintenance(record, f"Maintenance recorded: {record.description[:80]}")

        self.db.commit()
        self.db.refresh(record)
        return record

    # ------------------------------------------------------------------
    def list_maintenance(self, *, skip: int = 0, limit: int | None = None) -> list[MaintenanceRecord]:
        return self.repo.list(skip=skip, limit=limit)

    def list_for_asset(self, asset_id: int) -> list[MaintenanceRecord]:
        self._get_asset(asset_id)
        return self.repo.list_for_asset(asset_id)

    def get_maintenance(self, maintenance_id: int) -> MaintenanceRecord:
        record = self.repo.get_by_id(maintenance_id)
        if record is None:
            raise NotFoundError(f"Maintenance record with id {maintenance_id} not found.")
        return record

    # ------------------------------------------------------------------
    def update_maintenance(self, maintenance_id: int, payload: MaintenanceUpdate) -> MaintenanceRecord:
        record = self.get_maintenance(maintenance_id)
        changes = payload.model_dump(exclude_unset=True)

        if not changes:
            return record

        # Reject explicit nulls for fields that cannot be cleared.
        for field in ("description", "maintenance_date", "cost", "status"):
            if field in changes and changes[field] is None:
                raise BusinessRuleError(f"Field '{field}' must not be null.")

        asset = self._get_asset(record.asset_id)
        old_status = record.status

        if "description" in changes:
            record.description = changes["description"].strip()
        if "maintenance_date" in changes:
            record.maintenance_date = changes["maintenance_date"]
        if "cost" in changes:
            record.cost = changes["cost"]
        if "status" in changes:
            new_status = changes["status"].value if hasattr(changes["status"], "value") else changes["status"]
            record.status = new_status

        self._apply_status_side_effects(record, asset, old_status)

        self._log_maintenance(
            record,
            f"Maintenance updated (status: {old_status} -> {record.status}).",
            extra={"old_status": old_status, "changed_fields": sorted(changes.keys())},
        )

        self.db.commit()
        self.db.refresh(record)
        return record

    # ------------------------------------------------------------------
    def _apply_status_side_effects(
        self, record: MaintenanceRecord, asset: Asset, old_status: str
    ) -> None:
        """Keep asset availability in sync when repair status changes."""
        new_status = record.status
        if new_status == old_status:
            return

        if new_status in MaintenanceStatus.OPEN:
            if asset.status == AssetStatus.AVAILABLE:
                asset.status = AssetStatus.UNDER_MAINTENANCE
        elif new_status in MaintenanceStatus.CLOSED:
            # Closing this record; check whether other open maintenance remains.
            if not self.repo.has_open_maintenance(asset.id, exclude_id=record.id):
                if asset.status == AssetStatus.UNDER_MAINTENANCE:
                    asset.status = AssetStatus.AVAILABLE

    # ------------------------------------------------------------------
    def _get_asset(self, asset_id: int) -> Asset:
        asset = self.assets.get_by_id(asset_id)
        if asset is None:
            raise NotFoundError(f"Asset with id {asset_id} not found.")
        return asset

    def _log_maintenance(
        self, record: MaintenanceRecord, description: str, extra: dict | None = None
    ) -> None:
        details: dict = {
            "maintenance_id": record.id,
            "status": record.status,
            "cost": str(record.cost),
            "maintenance_date": record.maintenance_date.isoformat() if record.maintenance_date else None,
        }
        if extra:
            details.update(extra)
        self.history.record(record.asset_id, HistoryEventType.MAINTENANCE, description, details)
