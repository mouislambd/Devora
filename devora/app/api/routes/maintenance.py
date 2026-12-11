"""Maintenance management routes."""

from __future__ import annotations

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from app.api.dependencies import require_authenticated_user
from app.core.database import get_db
from app.schemas.maintenance import MaintenanceCreate, MaintenanceResponse, MaintenanceUpdate
from app.services.maintenance_service import MaintenanceService

router = APIRouter(
    prefix="/maintenance",
    tags=["Maintenance"],
    dependencies=[Depends(require_authenticated_user)],
)


@router.post("", response_model=MaintenanceResponse, status_code=status.HTTP_201_CREATED)
def create_maintenance(payload: MaintenanceCreate, db: Session = Depends(get_db)) -> MaintenanceResponse:
    """Create a maintenance record."""
    service = MaintenanceService(db)
    return MaintenanceResponse.model_validate(service.create_maintenance(payload))


@router.get("", response_model=list[MaintenanceResponse])
def list_maintenance(
    skip: int = Query(default=0, ge=0),
    limit: int | None = Query(default=None, ge=1, le=1000),
    db: Session = Depends(get_db),
) -> list[MaintenanceResponse]:
    """List maintenance records."""
    service = MaintenanceService(db)
    return [MaintenanceResponse.model_validate(m) for m in service.list_maintenance(skip=skip, limit=limit)]


@router.patch("/{maintenance_id}", response_model=MaintenanceResponse)
def update_maintenance(
    maintenance_id: int, payload: MaintenanceUpdate, db: Session = Depends(get_db)
) -> MaintenanceResponse:
    """Update repair status, description, date, or cost."""
    service = MaintenanceService(db)
    return MaintenanceResponse.model_validate(service.update_maintenance(maintenance_id, payload))
