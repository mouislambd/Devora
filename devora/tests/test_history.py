"""Asset history tests."""

from __future__ import annotations

from fastapi.testclient import TestClient

from tests.conftest import make_asset

API = "/api/v1"


def test_registration_and_update_and_condition_events(client: TestClient) -> None:
    asset = make_asset(client, name="Computer", asset_tag="CMP-1", condition="good")

    client.put(f"{API}/assets/{asset['id']}", json={"name": "Computer Pro", "condition": "damaged"})
    client.put(f"{API}/assets/{asset['id']}", json={"description": "extra"})

    history = client.get(f"{API}/assets/{asset['id']}/history").json()
    assert len(history) >= 4

    event_types = [h["event_type"] for h in history]
    assert event_types[0] == "registration"
    assert event_types.count("information_update") >= 2
    assert event_types.count("condition_change") == 1

    for entry in history:
        assert entry["asset_id"] == asset["id"]
        assert entry["description"]
        assert entry["created_at"]


def test_full_lifecycle_history(client: TestClient) -> None:
    asset = make_asset(client, name="Projector", asset_tag="PRJ-1")

    client.put(f"{API}/assets/{asset['id']}", json={"condition": "fair"})
    allocation = client.post(f"{API}/allocations", json={"asset_id": asset["id"], "allocated_to": "Jane"}).json()
    client.post(f"{API}/allocations/{allocation['id']}/return")
    maintenance = client.post(f"{API}/maintenance", json={"asset_id": asset["id"], "description": "Service"}).json()
    client.patch(f"{API}/maintenance/{maintenance['id']}", json={"status": "completed"})

    history = client.get(f"{API}/assets/{asset['id']}/history").json()
    event_types = [h["event_type"] for h in history]

    for expected in ("registration", "information_update", "condition_change", "allocation", "return", "maintenance"):
        assert expected in event_types, expected

    # chronological order
    created = [h["created_at"] for h in history]
    assert created == sorted(created)


def test_history_for_missing_asset(client: TestClient) -> None:
    assert client.get(f"{API}/assets/9999/history").status_code == 404
