"""Asset allocation routes."""

from __future__ import annotations

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from app.api.dependencies import require_authenticated_user
from app.core.database import get_db
from app.schemas.allocation import AllocationCreate, AllocationResponse, AllocationReturn
from app.services.allocation_service import AllocationService

router = APIRouter(
    prefix="/allocations",
    tags=["Allocations"],
    dependencies=[Depends(require_authenticated_user)],
)


@router.post("", response_model=AllocationResponse, status_code=status.HTTP_201_CREATED)
def create_allocation(payload: AllocationCreate, db: Session = Depends(get_db)) -> AllocationResponse:
    """Assign an available asset to a person or department."""
    service = AllocationService(db)
    return AllocationResponse.model_validate(service.allocate(payload))


@router.get("", response_model=list[AllocationResponse])
def list_allocations(
    skip: int = Query(default=0, ge=0),
    limit: int | None = Query(default=None, ge=1, le=1000),
    db: Session = Depends(get_db),
) -> list[AllocationResponse]:
    """List allocations."""
    service = AllocationService(db)
    return [AllocationResponse.model_validate(a) for a in service.list_allocations(skip=skip, limit=limit)]


@router.post("/{allocation_id}/return", response_model=AllocationResponse)
def return_asset(
    allocation_id: int,
    payload: AllocationReturn | None = None,
    db: Session = Depends(get_db),
) -> AllocationResponse:
    """Record return of an allocated asset."""
    service = AllocationService(db)
    return AllocationResponse.model_validate(service.return_asset(allocation_id, payload))
