"""Authentication, RBAC, and user schema tests."""

from __future__ import annotations

from collections.abc import Generator

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.dependencies import require_authenticated_user
from app.core.database import get_db
from app.core.exceptions import UnauthorizedError
from app.core.security import create_access_token, hash_password, verify_password
from app.main import create_app
from app.models.user import User, UserRole


@pytest.fixture()
def auth_client(db: Session) -> Generator[TestClient, None, None]:
    application = create_app()

    def override_get_db() -> Generator[Session, None, None]:
        yield db

    application.dependency_overrides[get_db] = override_get_db
    application.dependency_overrides.pop(require_authenticated_user, None)
    with TestClient(application, raise_server_exceptions=False) as test_client:
        yield test_client


def register_payload(**overrides: object) -> dict[str, object]:
    payload: dict[str, object] = {
        "full_name": "Ada Lovelace",
        "email": "ada@example.com",
        "password": "secure-password",
    }
    payload.update(overrides)
    return payload


def register(client: TestClient, **overrides: object) -> dict:
    response = client.post("/api/v1/auth/register", json=register_payload(**overrides))
    assert response.status_code == 201, response.text
    return response.json()


def login(client: TestClient, email: str = "ada@example.com", password: str = "secure-password") -> dict:
    response = client.post("/api/v1/auth/login", json={"email": email, "password": password})
    assert response.status_code == 200, response.text
    return response.json()


def bearer(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


def add_db_user(db: Session, *, email: str, role: str, password: str = "secure-password") -> User:
    user = User(
        full_name="Database User",
        email=email,
        password_hash=hash_password(password),
        is_active=True,
        role=role,
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    return user


def test_password_hashing_roundtrip_and_not_plaintext() -> None:
    hashed = hash_password("secure-password")
    assert hashed != "secure-password"
    assert hashed.startswith("$2")
    assert verify_password("secure-password", hashed)
    assert not verify_password("wrong-password", hashed)
    assert not verify_password("secure-password", "not-a-bcrypt-hash")


def test_expired_token_rejected(auth_client: TestClient) -> None:
    user = register(auth_client)
    token = create_access_token(subject=str(user["id"]), expires_minutes=-1)
    response = auth_client.get("/api/v1/auth/me", headers=bearer(token))
    assert response.status_code == 401
    assert response.headers["WWW-Authenticate"] == "Bearer"


def test_invalid_token_rejected(auth_client: TestClient) -> None:
    response = auth_client.get("/api/v1/auth/me", headers=bearer("not.a.valid.token"))
    assert response.status_code == 401


def test_inactive_user_rejected(auth_client: TestClient, db: Session) -> None:
    user = register(auth_client)
    db_user = db.get(User, user["id"])
    assert db_user is not None
    db_user.is_active = False
    db.commit()

    token = create_access_token(subject=str(user["id"]))
    response = auth_client.get("/api/v1/auth/me", headers=bearer(token))
    assert response.status_code == 401

    login_response = auth_client.post(
        "/api/v1/auth/login",
        json={"email": "ada@example.com", "password": "secure-password"},
    )
    assert login_response.status_code == 401


def test_register_creates_plain_user_with_hashed_password(auth_client: TestClient, db: Session) -> None:
    response = auth_client.post(
        "/api/v1/auth/register",
        json=register_payload(role="admin"),
    )
    assert response.status_code == 201, response.text
    body = response.json()
    assert body["full_name"] == "Ada Lovelace"
    assert body["email"] == "ada@example.com"
    assert body["role"] == UserRole.USER
    assert body["is_active"] is True
    assert "password" not in body
    assert "password_hash" not in body

    stored = db.scalar(select(User).where(User.email == "ada@example.com"))
    assert stored is not None
    assert stored.password_hash != "secure-password"
    assert verify_password("secure-password", stored.password_hash)
    assert stored.role == UserRole.USER


def test_register_duplicate_email_conflict(auth_client: TestClient) -> None:
    register(auth_client)
    response = auth_client.post("/api/v1/auth/register", json=register_payload())
    assert response.status_code == 409
    assert "already exists" in response.json()["detail"]


def test_register_validation(auth_client: TestClient) -> None:
    for bad in (
        {},
        register_payload(email="not-an-email"),
        register_payload(email=""),
        register_payload(password="short"),
        register_payload(password="x" * 73),
        register_payload(password="é" * 37),
        register_payload(full_name=""),
        register_payload(full_name="   "),
        register_payload(full_name="x" * 101),
    ):
        response = auth_client.post("/api/v1/auth/register", json=bad)
        assert response.status_code == 422, response.text
        assert response.json()["error"] == "ValidationError"
        if bad.get("password") in ("short", "x" * 73, "é" * 37):
            assert '"input"' not in response.text
            assert '"short"' not in response.text


def test_login_success_and_me(auth_client: TestClient) -> None:
    created = register(auth_client)
    token_response = login(auth_client)
    assert token_response["token_type"] == "bearer"
    assert token_response["expires_in"] == 60 * 60
    assert token_response["access_token"]

    me = auth_client.get("/api/v1/auth/me", headers=bearer(token_response["access_token"]))
    assert me.status_code == 200, me.text
    assert me.json()["id"] == created["id"]
    assert me.json()["email"] == created["email"]
    assert "password_hash" not in me.json()


def test_login_wrong_password_and_unknown_email(auth_client: TestClient) -> None:
    register(auth_client)
    for email, password in (("ada@example.com", "wrong-password"), ("nobody@example.com", "secure-password")):
        response = auth_client.post("/api/v1/auth/login", json={"email": email, "password": password})
        assert response.status_code == 401
        assert response.json()["detail"] == "Incorrect email or password."


def test_login_validation(auth_client: TestClient) -> None:
    for payload in ({}, {"email": "bad", "password": "x"}, {"email": "a@example.com"}, {"email": "a@example.com", "password": ""}):
        response = auth_client.post("/api/v1/auth/login", json=payload)
        assert response.status_code == 422


@pytest.mark.parametrize(
    ("method", "path", "payload"),
    [
        ("GET", "/", None),
        ("GET", "/docs", None),
        ("GET", "/redoc", None),
        ("GET", "/openapi.json", None),
        ("GET", "/api/v1/assets", None),
        ("POST", "/api/v1/assets", {"name": "X"}),
        ("GET", "/api/v1/categories", None),
        ("POST", "/api/v1/categories", {"name": "X"}),
        ("GET", "/api/v1/locations", None),
        ("GET", "/api/v1/allocations", None),
        ("GET", "/api/v1/maintenance", None),
        ("GET", "/api/v1/dashboard/stats", None),
        ("GET", "/api/v1/assets/1/history", None),
        ("PATCH", "/api/v1/users/1/role", {"role": "admin"}),
        ("GET", "/api/v1/auth/me", None),
    ],
)
def test_everything_except_health_login_register_requires_auth(
    auth_client: TestClient, method: str, path: str, payload: dict | None
) -> None:
    response = auth_client.request(method, path, json=payload)
    assert response.status_code == 401, response.text


@pytest.mark.parametrize("path", ["/health", "/health/ready"])
def test_health_is_public(auth_client: TestClient, path: str) -> None:
    response = auth_client.get(path)
    assert response.status_code == 200


def test_login_and_register_are_public(auth_client: TestClient) -> None:
    register(auth_client)
    token = login(auth_client)["access_token"]
    assert token

    headers = bearer(token)
    openapi = auth_client.get("/openapi.json", headers=headers)
    assert openapi.status_code == 200
    assert openapi.json()["info"]["title"].startswith("DEVORA")
    assert auth_client.get("/docs", headers=headers).status_code == 200
    assert auth_client.get("/redoc", headers=headers).status_code == 200


def test_missing_invalid_and_malformed_bearer_headers(auth_client: TestClient) -> None:
    for header in ({}, {"Authorization": "Basic abc"}, {"Authorization": "Bearer"}, {"Authorization": "Bearer x"}):
        response = auth_client.get("/api/v1/assets", headers=header)
        assert response.status_code == 401


def test_regular_user_cannot_change_roles(auth_client: TestClient) -> None:
    user = register(auth_client)
    token = login(auth_client)["access_token"]
    response = auth_client.patch(
        f"/api/v1/users/{user['id']}/role",
        json={"role": "admin"},
        headers=bearer(token),
    )
    assert response.status_code == 403

    still_user = auth_client.get("/api/v1/auth/me", headers=bearer(token)).json()
    assert still_user["role"] == UserRole.USER


def test_admin_can_set_user_role(auth_client: TestClient, db: Session) -> None:
    target = register(auth_client)
    admin = add_db_user(db, email="admin@example.com", role=UserRole.ADMIN)
    assert admin.role == UserRole.ADMIN

    admin_token_response = auth_client.post(
        "/api/v1/auth/login",
        json={"email": "admin@example.com", "password": "secure-password"},
    )
    assert admin_token_response.status_code == 200, admin_token_response.text
    admin_headers = bearer(admin_token_response.json()["access_token"])

    response = auth_client.patch(
        f"/api/v1/users/{target['id']}/role",
        json={"role": "admin"},
        headers=admin_headers,
    )
    assert response.status_code == 200, response.text
    assert response.json()["role"] == UserRole.ADMIN

    db_target = db.get(User, target["id"])
    assert db_target is not None
    assert db_target.role == UserRole.ADMIN


def test_admin_role_update_validation_and_missing_user(auth_client: TestClient, db: Session) -> None:
    add_db_user(db, email="admin@example.com", role=UserRole.ADMIN)
    admin_token = auth_client.post(
        "/api/v1/auth/login",
        json={"email": "admin@example.com", "password": "secure-password"},
    ).json()["access_token"]
    headers = bearer(admin_token)

    invalid = auth_client.patch("/api/v1/users/1/role", json={"role": "superuser"}, headers=headers)
    assert invalid.status_code == 422
    missing = auth_client.patch("/api/v1/users/999999/role", json={"role": "user"}, headers=headers)
    assert missing.status_code == 404


def test_db_rejects_invalid_role(db: Session) -> None:
    bad = User(
        full_name="Bad Role",
        email="bad-role@example.com",
        password_hash="x",
        is_active=True,
        role="superuser",
    )
    db.add(bad)
    with pytest.raises(Exception):
        db.commit()
    db.rollback()


def test_unauthorized_error_status() -> None:
    exc = UnauthorizedError()
    assert exc.status_code == 401
