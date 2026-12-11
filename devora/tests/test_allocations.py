"""Asset allocation + return tests; unavailable-asset protection."""

from __future__ import annotations

from fastapi.testclient import TestClient

from tests.conftest import make_asset

API = "/api/v1/allocations"

RETURNED = "returned"


def test_allocate_and_return(client: TestClient) -> None:
    asset = make_asset(client, name="Computer", asset_tag="CMP-1")

    response = client.post(
        API,
        json={
            "asset_id": asset["id"],
            "allocated_to": "Jane Doe",
            "recipient_type": "person",
            "notes": "For lab session",
        },
    )
    assert response.status_code == 201, response.text
    allocation = response.json()
    assert allocation["asset_id"] == asset["id"]
    assert allocation["allocated_to"] == "Jane Doe"
    assert allocation["recipient_type"] == "person"
    assert allocation["status"] == "active"
    assert allocation["allocation_date"]
    assert allocation["return_date"] is None

    # asset is now allocated
    asset_now = client.get(f"/api/v1/assets/{asset['id']}").json()
    assert asset_now["status"] == "allocated"

    listing = client.get(API)
    assert listing.status_code == 200
    assert len(listing.json()) == 1

    returned = client.post(f"{API}/{allocation['id']}/return")
    assert returned.status_code == 200, returned.text
    body = returned.json()
    assert body["status"] == RETURNED
    assert body["return_date"] is not None

    asset_after = client.get(f"/api/v1/assets/{asset['id']}").json()
    assert asset_after["status"] == "available"


def test_allocate_to_department(client: TestClient) -> None:
    asset = make_asset(client, name="Projector", asset_tag="PRJ-1")
    response = client.post(
        API,
        json={"asset_id": asset["id"], "allocated_to": "IT Department", "recipient_type": "department"},
    )
    assert response.status_code == 201
    assert response.json()["recipient_type"] == "department"


def test_record_explicit_allocation_and_return_dates(client: TestClient) -> None:
    asset = make_asset(client, name="Router", asset_tag="RTR-1")
    response = client.post(
        API,
        json={
            "asset_id": asset["id"],
            "allocated_to": "John",
            "allocation_date": "2026-12-01T09:00:00Z",
        },
    )
    assert response.status_code == 201
    allocation = response.json()
    assert allocation["allocation_date"].startswith("2026-12-01")

    returned = client.post(f"{API}/{allocation['id']}/return", json={"return_date": "2026-12-05T17:00:00Z"})
    assert returned.status_code == 200
    assert returned.json()["return_date"].startswith("2026-12-05")


def test_prevent_assigning_unavailable_asset(client: TestClient) -> None:
    asset = make_asset(client, name="Computer", asset_tag="CMP-1")

    # 1) already allocated
    first = client.post(API, json={"asset_id": asset["id"], "allocated_to": "Jane"})
    assert first.status_code == 201
    allocation_id = first.json()["id"]

    second = client.post(API, json={"asset_id": asset["id"], "allocated_to": "John"})
    assert second.status_code == 409

    # 2) after return, available again
    client.post(f"{API}/{allocation_id}/return")
    ok = client.post(API, json={"asset_id": asset["id"], "allocated_to": "John"})
    assert ok.status_code == 201
    client.post(f"{API}/{ok.json()['id']}/return")

    # 3) retired asset
    client.put(f"/api/v1/assets/{asset['id']}", json={"status": "retired"})
    retired = client.post(API, json={"asset_id": asset["id"], "allocated_to": "Sue"})
    assert retired.status_code == 409


def test_prevent_assigning_under_maintenance_asset(client: TestClient) -> None:
    asset = make_asset(client, name="Computer", asset_tag="CMP-1")
    created = client.post(
        "/api/v1/maintenance", json={"asset_id": asset["id"], "description": "Repair"}
    )
    assert created.status_code == 201
    asset_now = client.get(f"/api/v1/assets/{asset['id']}").json()
    assert asset_now["status"] == "under_maintenance"

    response = client.post(API, json={"asset_id": asset["id"], "allocated_to": "Jane"})
    assert response.status_code == 409


def test_missing_asset_or_allocation(client: TestClient) -> None:
    assert client.post(API, json={"asset_id": 9999, "allocated_to": "Jane"}).status_code == 404
    assert client.post(f"{API}/9999/return").status_code == 404


def test_cannot_return_twice(client: TestClient) -> None:
    asset = make_asset(client, name="Computer", asset_tag="CMP-1")
    allocation = client.post(API, json={"asset_id": asset["id"], "allocated_to": "Jane"}).json()

    first = client.post(f"{API}/{allocation['id']}/return")
    assert first.status_code == 200
    second = client.post(f"{API}/{allocation['id']}/return")
    assert second.status_code == 409


def test_validation(client: TestClient) -> None:
    asset = make_asset(client, name="Computer", asset_tag="CMP-1")
    assert client.post(API, json={"asset_id": asset["id"]}).status_code == 422
    assert client.post(API, json={"asset_id": asset["id"], "allocated_to": ""}).status_code == 422
    assert client.post(API, json={"asset_id": asset["id"], "allocated_to": "x", "recipient_type": "robot"}).status_code == 422
    assert client.post(API, json={"asset_id": -1, "allocated_to": "x"}).status_code == 422
    assert client.post(API, json={"asset_id": asset["id"], "allocated_to": "x", "allocation_date": "not-a-date"}).status_code == 422


def test_allocation_history(client: TestClient) -> None:
    asset = make_asset(client, name="Computer", asset_tag="CMP-1")
    allocation = client.post(API, json={"asset_id": asset["id"], "allocated_to": "Jane"}).json()
    client.post(f"{API}/{allocation['id']}/return")

    history = client.get(f"/api/v1/assets/{asset['id']}/history").json()
    event_types = [h["event_type"] for h in history]
    assert "allocation" in event_types
    assert "return" in event_types
    # ordering: allocation before return
    assert event_types.index("allocation") < event_types.index("return")
