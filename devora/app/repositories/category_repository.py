"""Category repository."""

from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.category import Category


class CategoryRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def get_by_id(self, category_id: int) -> Category | None:
        return self.db.get(Category, category_id)

    def get_by_name(self, name: str) -> Category | None:
        stmt = select(Category).where(Category.name == name)
        return self.db.scalar(stmt)

    def get_by_name_excluding(self, name: str, category_id: int) -> Category | None:
        stmt = select(Category).where(Category.name == name, Category.id != category_id)
        return self.db.scalar(stmt)

    def list(self) -> list[Category]:
        stmt = select(Category).order_by(Category.id)
        return list(self.db.scalars(stmt).all())

    def add(self, category: Category) -> Category:
        self.db.add(category)
        self.db.flush()
        return category

    def delete(self, category: Category) -> None:
        self.db.delete(category)
        self.db.flush()
