"""Maintenance management tests."""

from __future__ import annotations

from fastapi.testclient import TestClient

from tests.conftest import make_asset

API = "/api/v1/maintenance"


def test_create_maintenance_record(client: TestClient) -> None:
    asset = make_asset(client, name="Computer", asset_tag="CMP-1")
    response = client.post(
        API,
        json={
            "asset_id": asset["id"],
            "description": "Replace keyboard",
            "maintenance_date": "2026-12-09T10:00:00Z",
            "cost": "49.99",
            "status": "scheduled",
        },
    )
    assert response.status_code == 201, response.text
    body = response.json()
    assert body["asset_id"] == asset["id"]
    assert body["description"] == "Replace keyboard"
    assert body["maintenance_date"].startswith("2026-12-09")
    assert float(body["cost"]) == 49.99
    assert body["status"] == "scheduled"
    assert body["created_at"]
    assert body["updated_at"]


def test_maintenance_marks_available_asset_under_maintenance(client: TestClient) -> None:
    asset = make_asset(client, name="Computer", asset_tag="CMP-1")
    client.post(API, json={"asset_id": asset["id"], "description": "Repair"})

    asset_now = client.get(f"/api/v1/assets/{asset['id']}").json()
    assert asset_now["status"] == "under_maintenance"


def test_update_repair_status_description_date_cost(client: TestClient) -> None:
    asset = make_asset(client, name="Computer", asset_tag="CMP-1")
    created = client.post(API, json={"asset_id": asset["id"], "description": "Repair", "cost": "10.00"}).json()

    response = client.patch(
        f"{API}/{created['id']}",
        json={
            "status": "in_progress",
            "description": "Repairing display",
            "maintenance_date": "2026-12-10T11:00:00Z",
            "cost": "75.50",
        },
    )
    assert response.status_code == 200, response.text
    body = response.json()
    assert body["status"] == "in_progress"
    assert body["description"] == "Repairing display"
    assert body["maintenance_date"].startswith("2026-12-10")
    assert float(body["cost"]) == 75.5


def test_completing_last_open_maintenance_restores_available(client: TestClient) -> None:
    asset = make_asset(client, name="Computer", asset_tag="CMP-1")
    created = client.post(API, json={"asset_id": asset["id"], "description": "Repair"}).json()

    patched = client.patch(f"{API}/{created['id']}", json={"status": "in_progress"})
    assert patched.json()["status"] == "in_progress"
    still_down = client.get(f"/api/v1/assets/{asset['id']}").json()
    assert still_down["status"] == "under_maintenance"

    done = client.patch(f"{API}/{created['id']}", json={"status": "completed"})
    assert done.status_code == 200
    assert done.json()["status"] == "completed"

    restored = client.get(f"/api/v1/assets/{asset['id']}").json()
    assert restored["status"] == "available"


def test_cancelled_maintenance_restores_available(client: TestClient) -> None:
    asset = make_asset(client, name="Router", asset_tag="RTR-1")
    created = client.post(API, json={"asset_id": asset["id"], "description": "Check"}).json()
    client.patch(f"{API}/{created['id']}", json={"status": "cancelled"})
    restored = client.get(f"/api/v1/assets/{asset['id']}").json()
    assert restored["status"] == "available"


def test_multiple_open_maintenance_requires_all_closed(client: TestClient) -> None:
    asset = make_asset(client, name="Computer", asset_tag="CMP-1")
    first = client.post(API, json={"asset_id": asset["id"], "description": "A"}).json()
    second = client.post(API, json={"asset_id": asset["id"], "description": "B"}).json()

    client.patch(f"{API}/{first['id']}", json={"status": "completed"})
    still = client.get(f"/api/v1/assets/{asset['id']}").json()
    assert still["status"] == "under_maintenance"

    client.patch(f"{API}/{second['id']}", json={"status": "completed"})
    done = client.get(f"/api/v1/assets/{asset['id']}").json()
    assert done["status"] == "available"


def test_maintenance_history_and_per_asset_history(client: TestClient) -> None:
    asset = make_asset(client, name="Computer", asset_tag="CMP-1")
    created = client.post(API, json={"asset_id": asset["id"], "description": "Repair", "cost": "10.00"}).json()
    client.patch(f"{API}/{created['id']}", json={"status": "completed", "cost": "12.50"})

    listing = client.get(API).json()
    assert len(listing) == 1

    history = client.get(f"/api/v1/assets/{asset['id']}/history").json()
    maintenance_events = [h for h in history if h["event_type"] == "maintenance"]
    assert len(maintenance_events) >= 2
    event_types = [h["event_type"] for h in history]
    assert "maintenance" in event_types


def test_missing_asset_and_record(client: TestClient) -> None:
    assert client.post(API, json={"asset_id": 9999, "description": "x"}).status_code == 404
    assert client.patch(f"{API}/9999", json={"status": "completed"}).status_code == 404


def test_validation(client: TestClient) -> None:
    asset = make_asset(client, name="Computer", asset_tag="CMP-1")
    assert client.post(API, json={"asset_id": asset["id"], "description": ""}).status_code == 422
    assert client.post(API, json={"asset_id": asset["id"]}).status_code == 422
    assert client.post(API, json={"asset_id": asset["id"], "description": "x", "cost": -1}).status_code == 422
    assert client.post(API, json={"asset_id": asset["id"], "description": "x", "cost": "abc"}).status_code == 422
    assert client.post(API, json={"asset_id": asset["id"], "description": "x", "status": "broken"}).status_code == 422
    assert client.post(API, json={"asset_id": asset["id"], "description": "x", "maintenance_date": "nope"}).status_code == 422

    created = client.post(API, json={"asset_id": asset["id"], "description": "x"}).json()
    assert client.patch(f"{API}/{created['id']}", json={"status": "broken"}).status_code == 422
    assert client.patch(f"{API}/{created['id']}", json={"cost": -5}).status_code == 422
