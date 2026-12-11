"""Asset CRUD, validation, duplicate protection, history."""

from __future__ import annotations

from fastapi.testclient import TestClient

from tests.conftest import make_asset, make_category, make_location

API = "/api/v1"


def test_create_and_retrieve_asset(client: TestClient) -> None:
    created = make_asset(client, name="Computer", asset_tag="CMP-0001", condition="good")
    assert created["id"] >= 1
    assert created["name"] == "Computer"
    assert created["asset_tag"] == "CMP-0001"
    assert created["condition"] == "good"
    assert created["status"] == "available"
    assert created["category_id"] is None
    assert created["location_id"] is None
    assert created["created_at"]
    assert created["updated_at"]

    fetched = client.get(f"{API}/assets/{created['id']}")
    assert fetched.status_code == 200
    assert fetched.json()["asset_tag"] == "CMP-0001"


def test_asset_tag_generated_when_omitted(client: TestClient) -> None:
    response = client.post(f"{API}/assets", json={"name": "Projector"})
    assert response.status_code == 201, response.text
    body = response.json()
    assert body["asset_tag"].startswith("AST-")


def test_list_all_assets(client: TestClient) -> None:
    make_asset(client, name="Computer", asset_tag="CMP-1")
    make_asset(client, name="Projector", asset_tag="PRJ-1")
    make_asset(client, name="Router", asset_tag="RTR-1")

    response = client.get(f"{API}/assets")
    assert response.status_code == 200
    items = response.json()
    assert len(items) == 3
    names = {item["name"] for item in items}
    assert names == {"Computer", "Projector", "Router"}


def test_update_asset_information_and_condition(client: TestClient) -> None:
    asset = make_asset(client, name="Computer", asset_tag="CMP-1", condition="good")

    response = client.put(
        f"{API}/assets/{asset['id']}",
        json={"name": "Computer Pro", "condition": "damaged", "description": "Updated"},
    )
    assert response.status_code == 200, response.text
    body = response.json()
    assert body["name"] == "Computer Pro"
    assert body["condition"] == "damaged"
    assert body["description"] == "Updated"

    history = client.get(f"{API}/assets/{asset['id']}/history").json()
    event_types = [h["event_type"] for h in history]
    assert "registration" in event_types
    assert "information_update" in event_types
    assert "condition_change" in event_types

    condition_events = [h for h in history if h["event_type"] == "condition_change"]
    assert condition_events[-1]["details"]["old_condition"] == "good"
    assert condition_events[-1]["details"]["new_condition"] == "damaged"


def test_update_location_and_category(client: TestClient) -> None:
    category = make_category(client, name="Computer")
    location = make_location(client, name="Lab A")
    asset = make_asset(client, name="Computer", asset_tag="CMP-1")

    response = client.put(
        f"{API}/assets/{asset['id']}",
        json={"category_id": category["id"], "location_id": location["id"]},
    )
    assert response.status_code == 200
    body = response.json()
    assert body["category_id"] == category["id"]
    assert body["location_id"] == location["id"]


def test_delete_asset(client: TestClient) -> None:
    asset = make_asset(client, name="Computer", asset_tag="CMP-1")
    response = client.delete(f"{API}/assets/{asset['id']}")
    assert response.status_code == 204

    follow_up = client.get(f"{API}/assets/{asset['id']}")
    assert follow_up.status_code == 404


def test_missing_asset_returns_404(client: TestClient) -> None:
    assert client.get(f"{API}/assets/9999").status_code == 404
    assert client.put(f"{API}/assets/9999", json={"name": "x"}).status_code == 404
    assert client.delete(f"{API}/assets/9999").status_code == 404
    assert client.get(f"{API}/assets/9999/history").status_code == 404


def test_duplicate_asset_identifier_rejected(client: TestClient) -> None:
    make_asset(client, name="Computer", asset_tag="DUP-1")
    response = client.post(f"{API}/assets", json={"name": "Other", "asset_tag": "DUP-1"})
    assert response.status_code == 409

    # renaming another asset onto an existing tag is rejected too
    other = make_asset(client, name="Projector", asset_tag="DUP-2")
    rename = client.put(f"{API}/assets/{other['id']}", json={"asset_tag": "DUP-1"})
    assert rename.status_code == 409


def test_request_validation(client: TestClient) -> None:
    assert client.post(f"{API}/assets", json={"name": ""}).status_code == 422
    assert client.post(f"{API}/assets", json={"name": "   "}).status_code == 422
    assert client.post(f"{API}/assets", json={"name": "x", "category_id": -1}).status_code == 422
    assert client.post(f"{API}/assets", json={"name": "x", "condition": ""}).status_code == 422
    assert client.post(f"{API}/assets", json={}).status_code == 422
    assert client.get(f"{API}/assets/not-an-int").status_code == 422
    # unknown referenced category / location
    assert client.post(f"{API}/assets", json={"name": "x", "category_id": 999}).status_code == 404
    assert client.post(f"{API}/assets", json={"name": "x", "location_id": 999}).status_code == 404
