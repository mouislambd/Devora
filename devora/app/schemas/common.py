"""Schemas shared across modules."""

from __future__ import annotations

from pydantic import BaseModel, ConfigDict


class ORMModel(BaseModel):
    """Pydantic model that can read attributes from SQLAlchemy ORM objects."""

    model_config = ConfigDict(from_attributes=True)
