from __future__ import annotations

from collections.abc import Generator

import pytest
from fastapi import FastAPI, HTTPException
from fastapi.testclient import TestClient
from sqlalchemy.exc import SQLAlchemyError

from app.core.config import Settings, get_settings
from app.main import create_app


@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        ("postgresql://user:pass@localhost:5432/devora", "postgresql+psycopg://user:pass@localhost:5432/devora"),
        ("postgres://user:pass@localhost:5432/devora", "postgresql+psycopg://user:pass@localhost:5432/devora"),
        ("postgresql+psycopg://user:pass@localhost:5432/devora", "postgresql+psycopg://user:pass@localhost:5432/devora"),
        ("postgresql://user:pass@localhost/db?sslmode=require", "postgresql+psycopg://user:pass@localhost/db?sslmode=require"),
    ],
)
def test_database_url_scheme_normalization(raw: str, expected: str) -> None:
    assert Settings(database_url=raw).sqlalchemy_database_url == expected


@pytest.fixture()
def reset_settings() -> Generator[None, None, None]:
    get_settings.cache_clear()
    yield
    get_settings.cache_clear()


def test_cors_disabled_by_default(reset_settings: None, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("CORS_ORIGINS", raising=False)
    app = create_app()
    client = TestClient(app, raise_server_exceptions=False)
    response = client.options(
        "/api/v1/assets",
        headers={"Origin": "https://app.example.com", "Access-Control-Request-Method": "GET"},
    )
    assert "access-control-allow-origin" not in response.headers


def test_cors_requires_explicit_matching_origins(reset_settings: None, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("CORS_ORIGINS", "https://app.example.com,https://admin.example.com")
    app = create_app()
    client = TestClient(app, raise_server_exceptions=False)

    allowed = client.options(
        "/api/v1/assets",
        headers={
            "Origin": "https://app.example.com",
            "Access-Control-Request-Method": "GET",
            "Access-Control-Request-Headers": "Authorization,Content-Type",
        },
    )
    assert allowed.headers["access-control-allow-origin"] == "https://app.example.com"
    assert "authorization" in allowed.headers["access-control-allow-headers"].lower()
    assert "content-type" in allowed.headers["access-control-allow-headers"].lower()

    denied = client.options(
        "/api/v1/assets",
        headers={"Origin": "https://evil.example.com", "Access-Control-Request-Method": "GET"},
    )
    assert "access-control-allow-origin" not in denied.headers


def test_cors_rejects_wildcard(reset_settings: None, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("CORS_ORIGINS", "*")
    with pytest.raises(RuntimeError, match="not '\\*'"):
        create_app()


def test_http_exception_consistent_shape() -> None:
    app = create_app()

    @app.get("/_test_http")
    def test_http() -> None:
        raise HTTPException(status_code=418, detail="teapot")

    client = TestClient(app, raise_server_exceptions=False)
    response = client.get("/_test_http")
    assert response.status_code == 418
    assert response.json() == {"detail": "teapot", "error": "HTTPException"}


def test_unhandled_and_database_errors_are_sanitized_and_logs_do_not_echo_secrets(caplog: pytest.LogCaptureFixture) -> None:
    app = create_app()

    @app.get("/_test_boom")
    def test_boom() -> None:
        raise RuntimeError("super-secret-token-value")

    @app.get("/_test_db")
    def test_db() -> None:
        raise SQLAlchemyError("postgresql://user:super-secret-password@host/db SELECT secret")

    client = TestClient(app, raise_server_exceptions=False)
    with caplog.at_level("ERROR"):
        boom = client.get("/_test_boom")
        db = client.get("/_test_db")

    assert boom.status_code == 500
    assert boom.json() == {"detail": "Internal server error.", "error": "InternalServerError"}
    assert "super-secret-token-value" not in boom.text
    assert db.status_code == 503
    assert "super-secret-password" not in db.text
    assert "super-secret-token-value" not in caplog.text
    assert "super-secret-password" not in caplog.text
    assert "postgresql://user:" not in caplog.text
    assert "SELECT secret" not in caplog.text


def test_openapi_docs_available(app: FastAPI) -> None:
    client = TestClient(app, raise_server_exceptions=False)
    assert client.get("/openapi.json").status_code == 200
    assert client.get("/docs").status_code == 200
