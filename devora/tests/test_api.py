"""End-to-end API verification for every required endpoint."""

from __future__ import annotations

from fastapi.testclient import TestClient

API = "/api/v1"


def test_health_and_root(client: TestClient) -> None:
    root = client.get("/")
    assert root.status_code == 200
    body = root.json()
    assert body["name"] == "DEVORA"
    assert body["status"] == "ok"

    health = client.get("/health")
    assert health.status_code == 200
    assert health.json()["status"] == "healthy"


def test_openapi_docs_available(client: TestClient) -> None:
    response = client.get("/openapi.json")
    assert response.status_code == 200
    spec = response.json()
    assert spec["info"]["title"].startswith("DEVORA")

    required_paths = {
        "/": {"get"},
        "/health": {"get"},
        f"{API}/assets": {"post", "get"},
        f"{API}/assets/{{asset_id}}": {"get", "put", "delete"},
        f"{API}/categories": {"post", "get"},
        f"{API}/categories/{{category_id}}": {"get"},
        f"{API}/locations": {"post", "get"},
        f"{API}/allocations": {"post", "get"},
        f"{API}/allocations/{{allocation_id}}/return": {"post"},
        f"{API}/maintenance": {"post", "get"},
        f"{API}/maintenance/{{maintenance_id}}": {"patch"},
        f"{API}/assets/{{asset_id}}/history": {"get"},
        f"{API}/dashboard/stats": {"get"},
    }
    for path, methods in required_paths.items():
        assert path in spec["paths"], path
        for method in methods:
            assert method in spec["paths"][path], (path, method)

    assert client.get("/docs").status_code == 200


def test_full_workflow(client: TestClient) -> None:
    # category
    category = client.post(f"{API}/categories", json={"name": "Computer"}).json()
    # location
    location = client.post(f"{API}/locations", json={"name": "Lab A"}).json()
    # asset
    asset = client.post(
        f"{API}/assets",
        json={
            "name": "Computer",
            "asset_tag": "CMP-0001",
            "category_id": category["id"],
            "location_id": location["id"],
            "condition": "good",
        },
    ).json()
    asset_id = asset["id"]

    assert client.get(f"{API}/assets/{asset_id}").json()["name"] == "Computer"

    updated = client.put(f"{API}/assets/{asset_id}", json={"condition": "fair"}).json()
    assert updated["condition"] == "fair"

    allocation = client.post(
        f"{API}/allocations", json={"asset_id": asset_id, "allocated_to": "Jane", "recipient_type": "person"}
    ).json()
    client.post(f"{API}/allocations/{allocation['id']}/return")

    maintenance = client.post(
        f"{API}/maintenance",
        json={"asset_id": asset_id, "description": "Annual service", "cost": "25.00"},
    ).json()
    client.patch(f"{API}/maintenance/{maintenance['id']}", json={"status": "completed"})

    history = client.get(f"{API}/assets/{asset_id}/history").json()
    stats = client.get(f"{API}/dashboard/stats").json()
    assert stats["total_assets"] == 1
    assert stats["available_assets"] == 1
    assert stats["assets_by_category"]["Computer"] == 1
    assert stats["assets_by_condition"]["fair"] == 1
    assert len(history) >= 5

    assert client.delete(f"{API}/assets/{asset_id}").status_code == 204
