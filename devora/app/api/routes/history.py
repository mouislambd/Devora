"""Asset history routes."""

from __future__ import annotations

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.api.dependencies import require_authenticated_user
from app.core.database import get_db
from app.schemas.history import HistoryResponse
from app.services.history_service import HistoryService

router = APIRouter(
    prefix="/assets",
    tags=["History"],
    dependencies=[Depends(require_authenticated_user)],
)


@router.get("/{asset_id}/history", response_model=list[HistoryResponse])
def list_asset_history(asset_id: int, db: Session = Depends(get_db)) -> list[HistoryResponse]:
    """Chronological history: registration, updates, condition, allocation, return, maintenance."""
    service = HistoryService(db)
    return [HistoryResponse.model_validate(h) for h in service.list_for_asset(asset_id)]
