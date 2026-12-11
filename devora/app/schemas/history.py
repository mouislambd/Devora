"""Asset history schemas."""

from __future__ import annotations

from datetime import datetime
from typing import Any

from app.schemas.common import ORMModel


class HistoryResponse(ORMModel):
    id: int
    asset_id: int
    event_type: str
    description: str
    details: dict[str, Any] | None
    created_at: datetime
