"""AssetHistory model - chronological audit trail of important asset activity."""

from __future__ import annotations

from datetime import datetime
from typing import TYPE_CHECKING, Any

from sqlalchemy import JSON, DateTime, ForeignKey, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base

if TYPE_CHECKING:
    from app.models.asset import Asset


class HistoryEventType:
    REGISTRATION = "registration"
    INFORMATION_UPDATE = "information_update"
    ALLOCATION = "allocation"
    RETURN = "return"
    CONDITION_CHANGE = "condition_change"
    MAINTENANCE = "maintenance"

    ALL = (
        REGISTRATION,
        INFORMATION_UPDATE,
        ALLOCATION,
        RETURN,
        CONDITION_CHANGE,
        MAINTENANCE,
    )


class AssetHistory(Base):
    __tablename__ = "asset_history"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    asset_id: Mapped[int] = mapped_column(ForeignKey("assets.id"), nullable=False, index=True)

    event_type: Mapped[str] = mapped_column(String(50), nullable=False, index=True)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    details: Mapped[dict[str, Any] | None] = mapped_column(JSON, nullable=True)

    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    asset: Mapped["Asset"] = relationship(back_populates="history")

    def __repr__(self) -> str:  # pragma: no cover
        return f"AssetHistory(id={self.id!r}, asset_id={self.asset_id!r}, event_type={self.event_type!r})"
