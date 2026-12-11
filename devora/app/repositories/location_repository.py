"""Location repository."""

from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.location import Location


class LocationRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def get_by_id(self, location_id: int) -> Location | None:
        return self.db.get(Location, location_id)

    def get_by_name(self, name: str) -> Location | None:
        stmt = select(Location).where(Location.name == name)
        return self.db.scalar(stmt)

    def get_by_name_excluding(self, name: str, location_id: int) -> Location | None:
        stmt = select(Location).where(Location.name == name, Location.id != location_id)
        return self.db.scalar(stmt)

    def list(self) -> list[Location]:
        stmt = select(Location).order_by(Location.id)
        return list(self.db.scalars(stmt).all())

    def add(self, location: Location) -> Location:
        self.db.add(location)
        self.db.flush()
        return location
