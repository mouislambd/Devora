"""Asset allocation service - check-out, check-in, unavailable-asset protection."""

from __future__ import annotations

from datetime import datetime, timezone

from sqlalchemy.orm import Session

from app.core.exceptions import ConflictError, NotFoundError
from app.models.allocation import Allocation, AllocationStatus, RecipientType
from app.models.asset import Asset, AssetStatus
from app.models.history import HistoryEventType
from app.repositories.allocation_repository import AllocationRepository
from app.repositories.asset_repository import AssetRepository
from app.repositories.history_repository import HistoryRepository
from app.repositories.maintenance_repository import MaintenanceRepository
from app.schemas.allocation import AllocationCreate, AllocationReturn


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


class AllocationService:
    def __init__(self, db: Session) -> None:
        self.db = db
        self.repo = AllocationRepository(db)
        self.assets = AssetRepository(db)
        self.history = HistoryRepository(db)
        self.maintenance = MaintenanceRepository(db)

    # ------------------------------------------------------------------
    def allocate(self, payload: AllocationCreate) -> Allocation:
        """Assign an asset to a person or department.

        An asset can only be allocated when it is currently *available*;
        any other availability status (allocated, under maintenance, retired)
        is rejected.
        """
        asset = self.assets.get_by_id(payload.asset_id)
        if asset is None:
            raise NotFoundError(f"Asset with id {payload.asset_id} not found.")

        if asset.status != AssetStatus.AVAILABLE:
            raise ConflictError(
                f"Asset '{asset.name}' is not available (current status: {asset.status})."
            )

        if self.repo.get_active_for_asset(asset.id) is not None:
            raise ConflictError(f"Asset '{asset.name}' already has an active allocation.")

        allocation_date = payload.allocation_date or _utcnow()
        recipient_type = payload.recipient_type.value if payload.recipient_type else RecipientType.PERSON

        allocation = Allocation(
            asset_id=asset.id,
            allocated_to=payload.allocated_to.strip(),
            recipient_type=recipient_type,
            allocation_date=allocation_date,
            return_date=None,
            status=AllocationStatus.ACTIVE,
            notes=payload.notes.strip() if payload.notes else None,
        )
        self.repo.add(allocation)

        asset.status = AssetStatus.ALLOCATED

        self.history.record(
            asset.id,
            HistoryEventType.ALLOCATION,
            f"Asset allocated to {allocation.allocated_to} ({recipient_type}).",
            {
                "allocation_id": allocation.id,
                "allocated_to": allocation.allocated_to,
                "recipient_type": recipient_type,
                "allocation_date": allocation_date.isoformat(),
            },
        )

        self.db.commit()
        self.db.refresh(allocation)
        return allocation

    # ------------------------------------------------------------------
    def list_allocations(self, *, skip: int = 0, limit: int | None = None) -> list[Allocation]:
        return self.repo.list(skip=skip, limit=limit)

    def get_allocation(self, allocation_id: int) -> Allocation:
        allocation = self.repo.get_by_id(allocation_id)
        if allocation is None:
            raise NotFoundError(f"Allocation with id {allocation_id} not found.")
        return allocation

    def list_for_asset(self, asset_id: int) -> list[Allocation]:
        return self.repo.list_for_asset(asset_id)

    # ------------------------------------------------------------------
    def return_asset(self, allocation_id: int, payload: AllocationReturn | None = None) -> Allocation:
        """Record return of an allocated asset and free it up again."""
        allocation = self.repo.get_by_id(allocation_id)
        if allocation is None:
            raise NotFoundError(f"Allocation with id {allocation_id} not found.")

        if allocation.status == AllocationStatus.RETURNED or allocation.return_date is not None:
            raise ConflictError(f"Allocation {allocation_id} has already been returned.")

        return_date = (payload.return_date if payload else None) or _utcnow()

        allocation.return_date = return_date
        allocation.status = AllocationStatus.RETURNED

        asset = self.assets.get_by_id(allocation.asset_id)
        if asset is not None:
            if asset.status == AssetStatus.ALLOCATED:
                if self.maintenance.has_open_maintenance(asset.id):
                    asset.status = AssetStatus.UNDER_MAINTENANCE
                else:
                    asset.status = AssetStatus.AVAILABLE

            self.history.record(
                asset.id,
                HistoryEventType.RETURN,
                f"Asset returned by {allocation.allocated_to}.",
                {
                    "allocation_id": allocation.id,
                    "allocated_to": allocation.allocated_to,
                    "return_date": return_date.isoformat(),
                },
            )

        self.db.commit()
        self.db.refresh(allocation)
        return allocation
