"""Category service."""

from __future__ import annotations

from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.exceptions import ConflictError, NotFoundError
from app.models.category import Category
from app.repositories.asset_repository import AssetRepository
from app.repositories.category_repository import CategoryRepository
from app.schemas.category import CategoryCreate, CategoryUpdate


class CategoryService:
    def __init__(self, db: Session) -> None:
        self.db = db
        self.repo = CategoryRepository(db)
        self.assets = AssetRepository(db)

    def create_category(self, payload: CategoryCreate) -> Category:
        name = payload.name.strip()
        if self.repo.get_by_name(name) is not None:
            raise ConflictError(f"A category named '{name}' already exists.")

        category = Category(
            name=name,
            description=payload.description.strip() if payload.description else None,
        )
        self.repo.add(category)
        try:
            self.db.commit()
        except IntegrityError as exc:
            self.db.rollback()
            raise ConflictError(f"A category named '{name}' already exists.") from exc
        self.db.refresh(category)
        return category

    def list_categories(self) -> list[Category]:
        return self.repo.list()

    def get_category(self, category_id: int) -> Category:
        category = self.repo.get_by_id(category_id)
        if category is None:
            raise NotFoundError(f"Category with id {category_id} not found.")
        return category

    def update_category(self, category_id: int, payload: CategoryUpdate) -> Category:
        category = self.get_category(category_id)
        changes = payload.model_dump(exclude_unset=True)

        if "name" in changes:
            if changes["name"] is None:
                raise ConflictError("Category name must not be null.")
            new_name = changes["name"].strip()
            if new_name != category.name:
                if self.repo.get_by_name_excluding(new_name, category_id) is not None:
                    raise ConflictError(f"A category named '{new_name}' already exists.")
                category.name = new_name

        if "description" in changes:
            description = changes["description"]
            category.description = description.strip() if description else None

        try:
            self.db.commit()
        except IntegrityError as exc:
            self.db.rollback()
            raise ConflictError("Category name already exists.") from exc
        self.db.refresh(category)
        return category

    def delete_category(self, category_id: int) -> None:
        """Delete a category only when it is safe (no assets reference it)."""
        category = self.get_category(category_id)
        if self.assets.list_by_category(category_id):
            raise ConflictError(
                f"Category '{category.name}' cannot be deleted while assets reference it."
            )
        self.db.delete(category)
        self.db.commit()
