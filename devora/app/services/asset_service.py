"""Asset service - registration, retrieval, update, deletion, condition, availability."""

from __future__ import annotations

from uuid import uuid4

from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.exceptions import BusinessRuleError, ConflictError, NotFoundError
from app.models.asset import Asset, AssetStatus
from app.models.history import HistoryEventType
from app.repositories.asset_repository import AssetRepository
from app.repositories.category_repository import CategoryRepository
from app.repositories.history_repository import HistoryRepository
from app.repositories.location_repository import LocationRepository
from app.schemas.asset import AssetCreate, AssetUpdate

REQUIRED_ON_UPDATE = ("name", "asset_tag", "condition", "status")


class AssetService:
    def __init__(self, db: Session) -> None:
        self.db = db
        self.repo = AssetRepository(db)
        self.categories = CategoryRepository(db)
        self.locations = LocationRepository(db)
        self.history = HistoryRepository(db)

    # ------------------------------------------------------------------
    # CRUD
    # ------------------------------------------------------------------
    def create_asset(self, payload: AssetCreate) -> Asset:
        asset_tag = (payload.asset_tag or "").strip() or self._generate_asset_tag()
        name = payload.name.strip()
        condition = payload.condition.strip()

        if self.repo.get_by_asset_tag(asset_tag) is not None:
            raise ConflictError(f"An asset with asset_tag '{asset_tag}' already exists.")

        self._ensure_category(payload.category_id)
        self._ensure_location(payload.location_id)

        asset = Asset(
            asset_tag=asset_tag,
            name=name,
            description=(payload.description.strip() if payload.description else None),
            category_id=payload.category_id,
            location_id=payload.location_id,
            condition=condition,
            status=AssetStatus.AVAILABLE,
        )
        self.repo.add(asset)

        self.history.record(
            asset.id,
            HistoryEventType.REGISTRATION,
            f"Asset '{asset.name}' registered.",
            {"asset_tag": asset.asset_tag, "name": asset.name},
        )

        self._commit("An asset with this asset_tag already exists.")
        self.db.refresh(asset)
        return asset

    def list_assets(self, *, skip: int = 0, limit: int | None = None) -> list[Asset]:
        return self.repo.list(skip=skip, limit=limit)

    def get_asset(self, asset_id: int) -> Asset:
        asset = self.repo.get_by_id(asset_id)
        if asset is None:
            raise NotFoundError(f"Asset with id {asset_id} not found.")
        return asset

    def update_asset(self, asset_id: int, payload: AssetUpdate) -> Asset:
        asset = self.get_asset(asset_id)
        changes = payload.model_dump(exclude_unset=True)

        for field in REQUIRED_ON_UPDATE:
            if field in changes and changes[field] is None:
                raise BusinessRuleError(f"Field '{field}' must not be null.")

        old_condition = asset.condition
        condition_changed = False
        information_changed_fields: list[str] = []

        if "name" in changes:
            new_name = changes["name"].strip()
            if new_name != asset.name:
                asset.name = new_name
                information_changed_fields.append("name")

        if "asset_tag" in changes:
            new_tag = changes["asset_tag"].strip()
            if new_tag != asset.asset_tag:
                if self.repo.get_by_asset_tag_excluding(new_tag, asset_id) is not None:
                    raise ConflictError(f"An asset with asset_tag '{new_tag}' already exists.")
                asset.asset_tag = new_tag
                information_changed_fields.append("asset_tag")

        if "description" in changes:
            new_description = changes["description"].strip() if changes["description"] else None
            if new_description != asset.description:
                asset.description = new_description
                information_changed_fields.append("description")

        if "category_id" in changes:
            new_category_id = changes["category_id"]
            self._ensure_category(new_category_id)
            if new_category_id != asset.category_id:
                asset.category_id = new_category_id
                information_changed_fields.append("category_id")

        if "location_id" in changes:
            new_location_id = changes["location_id"]
            self._ensure_location(new_location_id)
            if new_location_id != asset.location_id:
                asset.location_id = new_location_id
                information_changed_fields.append("location_id")

        if "condition" in changes:
            new_condition = changes["condition"].strip()
            if new_condition != old_condition:
                asset.condition = new_condition
                condition_changed = True
                information_changed_fields.append("condition")

        if "status" in changes:
            new_status = changes["status"].value if hasattr(changes["status"], "value") else changes["status"]
            if new_status != asset.status:
                asset.status = new_status
                information_changed_fields.append("status")

        if information_changed_fields:
            self.history.record(
                asset.id,
                HistoryEventType.INFORMATION_UPDATE,
                "Asset information updated: " + ", ".join(sorted(information_changed_fields)),
                {"changed_fields": sorted(information_changed_fields)},
            )

        if condition_changed:
            self.history.record(
                asset.id,
                HistoryEventType.CONDITION_CHANGE,
                f"Condition changed from '{old_condition}' to '{asset.condition}'.",
                {"old_condition": old_condition, "new_condition": asset.condition},
            )

        self._commit("An asset with this asset_tag already exists.")
        self.db.refresh(asset)
        return asset

    def delete_asset(self, asset_id: int) -> None:
        asset = self.get_asset(asset_id)
        self.repo.delete(asset)
        self.db.commit()

    # ------------------------------------------------------------------
    # Internals
    # ------------------------------------------------------------------
    def _commit(self, conflict_detail: str) -> None:
        try:
            self.db.commit()
        except IntegrityError as exc:
            self.db.rollback()
            raise ConflictError(conflict_detail) from exc

    def _generate_asset_tag(self) -> str:
        while True:
            candidate = f"AST-{uuid4().hex[:12].upper()}"
            if self.repo.get_by_asset_tag(candidate) is None:
                return candidate

    def _ensure_category(self, category_id: int | None) -> None:
        if category_id is not None and self.categories.get_by_id(category_id) is None:
            raise NotFoundError(f"Category with id {category_id} not found.")

    def _ensure_location(self, location_id: int | None) -> None:
        if location_id is not None and self.locations.get_by_id(location_id) is None:
            raise NotFoundError(f"Location with id {location_id} not found.")
