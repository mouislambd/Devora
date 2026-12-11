"""Asset model - physical resource or equipment tracked by DEVORA."""

from __future__ import annotations

from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import DateTime, ForeignKey, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base

if TYPE_CHECKING:
    from app.models.allocation import Allocation
    from app.models.category import Category
    from app.models.history import AssetHistory
    from app.models.location import Location
    from app.models.maintenance import MaintenanceRecord


class AssetStatus:
    """Availability statuses for an asset (stored as short strings)."""

    AVAILABLE = "available"
    ALLOCATED = "allocated"
    UNDER_MAINTENANCE = "under_maintenance"
    RETIRED = "retired"

    ALL = (AVAILABLE, ALLOCATED, UNDER_MAINTENANCE, RETIRED)


class Asset(Base):
    __tablename__ = "assets"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    # Unique business identifier - prevents duplicate asset identifiers.
    asset_tag: Mapped[str] = mapped_column(String(100), unique=True, index=True, nullable=False)
    name: Mapped[str] = mapped_column(String(200), nullable=False, index=True)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)

    category_id: Mapped[int | None] = mapped_column(ForeignKey("categories.id"), nullable=True, index=True)
    location_id: Mapped[int | None] = mapped_column(ForeignKey("locations.id"), nullable=True, index=True)

    condition: Mapped[str] = mapped_column(String(50), nullable=False, default="good")
    status: Mapped[str] = mapped_column(
        String(50), nullable=False, default=AssetStatus.AVAILABLE, index=True
    )

    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )

    category: Mapped["Category | None"] = relationship(back_populates="assets")
    location: Mapped["Location | None"] = relationship(back_populates="assets")

    allocations: Mapped[list["Allocation"]] = relationship(
        back_populates="asset", cascade="all, delete-orphan"
    )
    maintenance_records: Mapped[list["MaintenanceRecord"]] = relationship(
        back_populates="asset", cascade="all, delete-orphan"
    )
    history: Mapped[list["AssetHistory"]] = relationship(
        back_populates="asset", cascade="all, delete-orphan", order_by="AssetHistory.created_at"
    )

    # ------------------------------------------------------------------
    # Convenience properties (future OOP extensions build on these)
    # ------------------------------------------------------------------
    @property
    def is_available(self) -> bool:
        return self.status == AssetStatus.AVAILABLE

    @property
    def condition_and_status(self) -> str:
        return f"{self.name}: condition={self.condition}, status={self.status}"

    def __repr__(self) -> str:  # pragma: no cover
        return f"Asset(id={self.id!r}, asset_tag={self.asset_tag!r}, name={self.name!r})"
