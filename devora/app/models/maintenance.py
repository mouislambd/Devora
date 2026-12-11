"""MaintenanceRecord model - maintenance / repair history for an asset."""

from __future__ import annotations

from datetime import datetime
from decimal import Decimal
from typing import TYPE_CHECKING

from sqlalchemy import DateTime, ForeignKey, Numeric, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base

if TYPE_CHECKING:
    from app.models.asset import Asset


class MaintenanceStatus:
    SCHEDULED = "scheduled"
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"
    CANCELLED = "cancelled"

    ALL = (SCHEDULED, IN_PROGRESS, COMPLETED, CANCELLED)
    OPEN = (SCHEDULED, IN_PROGRESS)
    CLOSED = (COMPLETED, CANCELLED)


class MaintenanceRecord(Base):
    __tablename__ = "maintenance_records"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    asset_id: Mapped[int] = mapped_column(ForeignKey("assets.id"), nullable=False, index=True)

    description: Mapped[str] = mapped_column(Text, nullable=False)
    maintenance_date: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )
    cost: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False, default=Decimal("0.00"))
    status: Mapped[str] = mapped_column(
        String(50), nullable=False, default=MaintenanceStatus.SCHEDULED, index=True
    )

    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )

    asset: Mapped["Asset"] = relationship(back_populates="maintenance_records")

    def __repr__(self) -> str:  # pragma: no cover
        return f"MaintenanceRecord(id={self.id!r}, asset_id={self.asset_id!r}, status={self.status!r})"
