"""Location management routes."""

from __future__ import annotations

from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.api.dependencies import require_authenticated_user
from app.core.database import get_db
from app.schemas.asset import AssetResponse
from app.schemas.location import LocationCreate, LocationResponse, LocationUpdate
from app.services.location_service import LocationService

router = APIRouter(
    prefix="/locations",
    tags=["Locations"],
    dependencies=[Depends(require_authenticated_user)],
)


@router.post("", response_model=LocationResponse, status_code=status.HTTP_201_CREATED)
def create_location(payload: LocationCreate, db: Session = Depends(get_db)) -> LocationResponse:
    """Register a location or department."""
    service = LocationService(db)
    return LocationResponse.model_validate(service.create_location(payload))


@router.get("", response_model=list[LocationResponse])
def list_locations(db: Session = Depends(get_db)) -> list[LocationResponse]:
    """List all locations."""
    service = LocationService(db)
    return [LocationResponse.model_validate(loc) for loc in service.list_locations()]


@router.get("/{location_id}", response_model=LocationResponse)
def get_location(location_id: int, db: Session = Depends(get_db)) -> LocationResponse:
    """Retrieve a location."""
    service = LocationService(db)
    return LocationResponse.model_validate(service.get_location(location_id))


@router.put("/{location_id}", response_model=LocationResponse)
def update_location(
    location_id: int, payload: LocationUpdate, db: Session = Depends(get_db)
) -> LocationResponse:
    """Update a location."""
    service = LocationService(db)
    return LocationResponse.model_validate(service.update_location(location_id, payload))


@router.get("/{location_id}/assets", response_model=list[AssetResponse])
def list_assets_at_location(location_id: int, db: Session = Depends(get_db)) -> list[AssetResponse]:
    """View assets by location."""
    service = LocationService(db)
    return [AssetResponse.model_validate(a) for a in service.list_assets_at_location(location_id)]


@router.post("/{location_id}/assets/{asset_id}", response_model=AssetResponse)
def assign_asset_to_location(
    location_id: int, asset_id: int, db: Session = Depends(get_db)
) -> AssetResponse:
    """Assign an asset to this location."""
    service = LocationService(db)
    return AssetResponse.model_validate(service.assign_asset_to_location(location_id, asset_id))
