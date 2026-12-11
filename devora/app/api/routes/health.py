"""Health and root endpoints."""

from __future__ import annotations

from fastapi import APIRouter, Depends
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.database import get_db

router = APIRouter(tags=["Health"])

settings = get_settings()


@router.get("/health")
def health() -> dict[str, str]:
    """Liveness check - the process is up. Does not require a database."""
    return {"status": "healthy", "service": "devora", "version": settings.app_version}


@router.get("/health/ready")
def readiness(db: Session = Depends(get_db)) -> dict[str, str]:
    """Readiness check - verify database connectivity."""
    db.execute(text("SELECT 1")).scalar_one()
    return {"status": "ready", "database": "ok"}
