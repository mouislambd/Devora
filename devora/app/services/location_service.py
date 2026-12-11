"""Location service - locations/departments and asset placement."""

from __future__ import annotations

from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.exceptions import ConflictError, NotFoundError
from app.models.asset import Asset
from app.models.history import HistoryEventType
from app.models.location import Location
from app.repositories.asset_repository import AssetRepository
from app.repositories.history_repository import HistoryRepository
from app.repositories.location_repository import LocationRepository
from app.schemas.location import LocationCreate, LocationUpdate


class LocationService:
    def __init__(self, db: Session) -> None:
        self.db = db
        self.repo = LocationRepository(db)
        self.assets = AssetRepository(db)
        self.history = HistoryRepository(db)

    def create_location(self, payload: LocationCreate) -> Location:
        name = payload.name.strip()
        if self.repo.get_by_name(name) is not None:
            raise ConflictError(f"A location named '{name}' already exists.")

        location = Location(
            name=name,
            description=payload.description.strip() if payload.description else None,
        )
        self.repo.add(location)
        try:
            self.db.commit()
        except IntegrityError as exc:
            self.db.rollback()
            raise ConflictError(f"A location named '{name}' already exists.") from exc
        self.db.refresh(location)
        return location

    def list_locations(self) -> list[Location]:
        return self.repo.list()

    def get_location(self, location_id: int) -> Location:
        location = self.repo.get_by_id(location_id)
        if location is None:
            raise NotFoundError(f"Location with id {location_id} not found.")
        return location

    def update_location(self, location_id: int, payload: LocationUpdate) -> Location:
        location = self.get_location(location_id)
        changes = payload.model_dump(exclude_unset=True)

        if "name" in changes:
            if changes["name"] is None:
                raise ConflictError("Location name must not be null.")
            new_name = changes["name"].strip()
            if new_name != location.name:
                if self.repo.get_by_name_excluding(new_name, location_id) is not None:
                    raise ConflictError(f"A location named '{new_name}' already exists.")
                location.name = new_name

        if "description" in changes:
            description = changes["description"]
            location.description = description.strip() if description else None

        try:
            self.db.commit()
        except IntegrityError as exc:
            self.db.rollback()
            raise ConflictError("Location name already exists.") from exc
        self.db.refresh(location)
        return location

    def list_assets_at_location(self, location_id: int) -> list[Asset]:
        self.get_location(location_id)  # 404 if missing
        return self.assets.list_by_location(location_id)

    def assign_asset_to_location(self, location_id: int, asset_id: int) -> Asset:
        """Assign (or re-assign) an asset to this location."""
        location = self.get_location(location_id)
        asset = self.assets.get_by_id(asset_id)
        if asset is None:
            raise NotFoundError(f"Asset with id {asset_id} not found.")

        if asset.location_id != location.id:
            old_location_id = asset.location_id
            asset.location_id = location.id
            self.history.record(
                asset.id,
                HistoryEventType.INFORMATION_UPDATE,
                f"Location changed from {old_location_id!r} to {location.name!r}.",
                {"changed_fields": ["location_id"], "location_id": location.id},
            )
            self.db.commit()
            self.db.refresh(asset)
        return asset
