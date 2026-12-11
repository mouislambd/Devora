"""Category management routes."""

from __future__ import annotations

from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.api.dependencies import require_authenticated_user
from app.core.database import get_db
from app.schemas.category import CategoryCreate, CategoryResponse, CategoryUpdate
from app.services.category_service import CategoryService

router = APIRouter(
    prefix="/categories",
    tags=["Categories"],
    dependencies=[Depends(require_authenticated_user)],
)


@router.post("", response_model=CategoryResponse, status_code=status.HTTP_201_CREATED)
def create_category(payload: CategoryCreate, db: Session = Depends(get_db)) -> CategoryResponse:
    """Create an asset category (e.g. Computer, Networking, Laboratory Equipment)."""
    service = CategoryService(db)
    return CategoryResponse.model_validate(service.create_category(payload))


@router.get("", response_model=list[CategoryResponse])
def list_categories(db: Session = Depends(get_db)) -> list[CategoryResponse]:
    """List all categories."""
    service = CategoryService(db)
    return [CategoryResponse.model_validate(c) for c in service.list_categories()]


@router.get("/{category_id}", response_model=CategoryResponse)
def get_category(category_id: int, db: Session = Depends(get_db)) -> CategoryResponse:
    """Retrieve a category."""
    service = CategoryService(db)
    return CategoryResponse.model_validate(service.get_category(category_id))


@router.put("/{category_id}", response_model=CategoryResponse)
def update_category(
    category_id: int, payload: CategoryUpdate, db: Session = Depends(get_db)
) -> CategoryResponse:
    """Update a category."""
    service = CategoryService(db)
    return CategoryResponse.model_validate(service.update_category(category_id, payload))


@router.patch("/{category_id}", response_model=CategoryResponse)
def patch_category(
    category_id: int, payload: CategoryUpdate, db: Session = Depends(get_db)
) -> CategoryResponse:
    """Update a category (partial)."""
    service = CategoryService(db)
    return CategoryResponse.model_validate(service.update_category(category_id, payload))


@router.delete("/{category_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_category(category_id: int, db: Session = Depends(get_db)) -> None:
    """Delete a category when it is safe (no assets reference it)."""
    service = CategoryService(db)
    service.delete_category(category_id)
    return None
