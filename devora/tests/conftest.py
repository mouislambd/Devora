"""Shared pytest fixtures - isolated in-memory SQLite test database.

Production PostgreSQL is never touched; tests create/drop schema only inside
this throwaway in-memory test database.
"""

from __future__ import annotations

import os
from collections.abc import Generator

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool

os.environ.setdefault("JWT_SECRET_KEY", "test-only-jwt-secret-not-for-production")

from app.api.dependencies import require_authenticated_user
from app.core.database import Base, get_db
from app.main import create_app
from app.models.user import User, UserRole
import app.models  # noqa: F401  (register models on Base.metadata)


@pytest.fixture()
def db() -> Generator[Session, None, None]:
    engine = create_engine(
        "sqlite+pysqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    TestingSessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False, expire_on_commit=False)
    Base.metadata.create_all(engine)
    session = TestingSessionLocal()
    try:
        yield session
    finally:
        session.close()
        Base.metadata.drop_all(engine)
        engine.dispose()


@pytest.fixture()
def app(db: Session) -> FastAPI:
    application = create_app()

    def override_get_db() -> Generator[Session, None, None]:
        yield db

    test_user = User(
        id=1,
        full_name="Test User",
        email="test.user@example.com",
        password_hash="!",
        is_active=True,
        role=UserRole.USER,
    )

    application.dependency_overrides[get_db] = override_get_db
    application.dependency_overrides[require_authenticated_user] = lambda: test_user
    return application


@pytest.fixture()
def client(app: FastAPI) -> Generator[TestClient, None, None]:
    with TestClient(app, raise_server_exceptions=False) as test_client:
        yield test_client


# ----------------------------------------------------------------------
# helpers
# ----------------------------------------------------------------------
def make_category(client: TestClient, name: str = "Computer", description: str | None = None) -> dict:
    response = client.post("/api/v1/categories", json={"name": name, "description": description})
    assert response.status_code == 201, response.text
    return response.json()


def make_location(client: TestClient, name: str = "Lab A", description: str | None = None) -> dict:
    response = client.post("/api/v1/locations", json={"name": name, "description": description})
    assert response.status_code == 201, response.text
    return response.json()


def make_asset(
    client: TestClient,
    *,
    name: str = "Dell Latitude",
    asset_tag: str = "CMP-0001",
    category_id: int | None = None,
    location_id: int | None = None,
    condition: str = "good",
    description: str | None = None,
) -> dict:
    payload: dict = {"name": name, "asset_tag": asset_tag, "condition": condition}
    if category_id is not None:
        payload["category_id"] = category_id
    if location_id is not None:
        payload["location_id"] = location_id
    if description is not None:
        payload["description"] = description
    response = client.post("/api/v1/assets", json=payload)
    assert response.status_code == 201, response.text
    return response.json()
