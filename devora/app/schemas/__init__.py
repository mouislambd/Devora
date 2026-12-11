"""Pydantic request/response schemas for DEVORA."""

from app.schemas.allocation import AllocationCreate, AllocationResponse, AllocationReturn
from app.schemas.asset import AssetCreate, AssetResponse, AssetUpdate
from app.schemas.category import CategoryCreate, CategoryResponse, CategoryUpdate
from app.schemas.dashboard import DashboardStats
from app.schemas.history import HistoryResponse
from app.schemas.location import LocationCreate, LocationResponse, LocationUpdate
from app.schemas.maintenance import MaintenanceCreate, MaintenanceResponse, MaintenanceUpdate
from app.schemas.user import Token, UserLogin, UserRegister, UserResponse, UserRoleUpdate

__all__ = [
    "AllocationCreate",
    "AllocationResponse",
    "AllocationReturn",
    "AssetCreate",
    "AssetResponse",
    "AssetUpdate",
    "CategoryCreate",
    "CategoryResponse",
    "CategoryUpdate",
    "DashboardStats",
    "HistoryResponse",
    "LocationCreate",
    "LocationResponse",
    "LocationUpdate",
    "MaintenanceCreate",
    "MaintenanceResponse",
    "MaintenanceUpdate",
    "Token",
    "UserLogin",
    "UserRegister",
    "UserResponse",
    "UserRoleUpdate",
]
