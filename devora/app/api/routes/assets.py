"""Asset management routes."""

from __future__ import annotations

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from app.api.dependencies import require_authenticated_user
from app.core.database import get_db
from app.schemas.asset import AssetCreate, AssetResponse, AssetUpdate
from app.services.asset_service import AssetService

router = APIRouter(
    prefix="/assets",
    tags=["Assets"],
    dependencies=[Depends(require_authenticated_user)],
)


@router.post("", response_model=AssetResponse, status_code=status.HTTP_201_CREATED)
def create_asset(payload: AssetCreate, db: Session = Depends(get_db)) -> AssetResponse:
    """Register a new asset."""
    service = AssetService(db)
    return AssetResponse.model_validate(service.create_asset(payload))


@router.get("", response_model=list[AssetResponse])
def list_assets(
    skip: int = Query(default=0, ge=0),
    limit: int | None = Query(default=None, ge=1, le=1000),
    db: Session = Depends(get_db),
) -> list[AssetResponse]:
    """List all assets."""
    service = AssetService(db)
    return [AssetResponse.model_validate(a) for a in service.list_assets(skip=skip, limit=limit)]


@router.get("/{asset_id}", response_model=AssetResponse)
def get_asset(asset_id: int, db: Session = Depends(get_db)) -> AssetResponse:
    """Retrieve asset details."""
    service = AssetService(db)
    return AssetResponse.model_validate(service.get_asset(asset_id))


@router.put("/{asset_id}", response_model=AssetResponse)
def update_asset(asset_id: int, payload: AssetUpdate, db: Session = Depends(get_db)) -> AssetResponse:
    """Update asset information, condition, location, category, availability."""
    service = AssetService(db)
    return AssetResponse.model_validate(service.update_asset(asset_id, payload))


@router.delete("/{asset_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_asset(asset_id: int, db: Session = Depends(get_db)) -> None:
    """Delete an asset."""
    service = AssetService(db)
    service.delete_asset(asset_id)
    return None
