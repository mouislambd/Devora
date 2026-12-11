"""Category management tests."""

from __future__ import annotations

from fastapi.testclient import TestClient

from tests.conftest import make_asset, make_category

API = "/api/v1/categories"


def test_create_category(client: TestClient) -> None:
    response = client.post(API, json={"name": "Computer", "description": "Computing devices"})
    assert response.status_code == 201, response.text
    body = response.json()
    assert body["id"] >= 1
    assert body["name"] == "Computer"
    assert body["description"] == "Computing devices"
    assert body["created_at"]
    assert body["updated_at"]


def test_category_examples(client: TestClient) -> None:
    make_category(client, name="Computer")
    make_category(client, name="Networking")
    make_category(client, name="Laboratory Equipment")

    listing = client.get(API)
    assert listing.status_code == 200
    names = {c["name"] for c in listing.json()}
    assert {"Computer", "Networking", "Laboratory Equipment"} <= names


def test_list_and_retrieve_category(client: TestClient) -> None:
    created = make_category(client, name="Office Equipment")
    fetched = client.get(f"{API}/{created['id']}")
    assert fetched.status_code == 200
    assert fetched.json()["name"] == "Office Equipment"

    assert client.get(f"{API}/9999").status_code == 404


def test_duplicate_category_name_rejected(client: TestClient) -> None:
    make_category(client, name="Computer")
    duplicate = client.post(API, json={"name": "Computer"})
    assert duplicate.status_code == 409


def test_update_category(client: TestClient) -> None:
    created = make_category(client, name="Computers", description="old")
    response = client.put(f"{API}/{created['id']}", json={"name": "Computer", "description": "new"})
    assert response.status_code == 200
    body = response.json()
    assert body["name"] == "Computer"
    assert body["description"] == "new"

    patched = client.patch(f"{API}/{created['id']}", json={"description": "patched"})
    assert patched.status_code == 200
    assert patched.json()["description"] == "patched"
    assert patched.json()["name"] == "Computer"


def test_update_duplicate_name_rejected(client: TestClient) -> None:
    make_category(client, name="Computer")
    other = make_category(client, name="Networking")
    response = client.put(f"{API}/{other['id']}", json={"name": "Computer"})
    assert response.status_code == 409


def test_validation(client: TestClient) -> None:
    assert client.post(API, json={"name": ""}).status_code == 422
    assert client.post(API, json={"name": "   "}).status_code == 422
    assert client.post(API, json={}).status_code == 422
    assert client.post(API, json={"name": "x" * 101}).status_code == 422


def test_delete_category_when_safe(client: TestClient) -> None:
    created = make_category(client, name="Temporary")
    response = client.delete(f"{API}/{created['id']}")
    assert response.status_code == 204
    assert client.get(f"{API}/{created['id']}").status_code == 404


def test_prevent_delete_category_with_assets(client: TestClient) -> None:
    created = make_category(client, name="Computer")
    make_asset(client, name="Computer", asset_tag="CMP-1", category_id=created["id"])

    response = client.delete(f"{API}/{created['id']}")
    assert response.status_code == 409

    # once no assets reference it, deletion is safe
    asset_listing = client.get("/api/v1/assets").json()
    asset_id = asset_listing[0]["id"]
    assert client.delete(f"/api/v1/assets/{asset_id}").status_code == 204
    assert client.delete(f"{API}/{created['id']}").status_code == 204
