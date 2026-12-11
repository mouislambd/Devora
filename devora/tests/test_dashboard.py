"""Dashboard statistics tests."""

from __future__ import annotations

from fastapi.testclient import TestClient

from tests.conftest import make_asset, make_category

API = "/api/v1/dashboard/stats"


def test_empty_dashboard(client: TestClient) -> None:
    response = client.get(API)
    assert response.status_code == 200
    body = response.json()
    assert body == {
        "total_assets": 0,
        "available_assets": 0,
        "allocated_assets": 0,
        "under_maintenance_assets": 0,
        "assets_by_category": {},
        "assets_by_condition": {},
    }


def test_dashboard_statistics(client: TestClient) -> None:
    computer_cat = make_category(client, name="Computer")
    networking_cat = make_category(client, name="Networking")

    asset1 = make_asset(client, name="Computer 1", asset_tag="CMP-1", category_id=computer_cat["id"], condition="good")
    asset2 = make_asset(client, name="Computer 2", asset_tag="CMP-2", category_id=computer_cat["id"], condition="damaged")
    asset3 = make_asset(client, name="Router", asset_tag="RTR-1", category_id=networking_cat["id"], condition="good")

    # asset1 stays available; asset2 gets allocated; asset3 under maintenance
    alloc = client.post("/api/v1/allocations", json={"asset_id": asset2["id"], "allocated_to": "Jane"})
    assert alloc.status_code == 201, alloc.text
    maint = client.post("/api/v1/maintenance", json={"asset_id": asset3["id"], "description": "Repair"})
    assert maint.status_code == 201, maint.text

    response = client.get(API)
    assert response.status_code == 200
    stats = response.json()

    assert stats["total_assets"] == 3
    assert stats["available_assets"] == 1
    assert stats["allocated_assets"] == 1
    assert stats["under_maintenance_assets"] == 1

    assert stats["assets_by_category"] == {"Computer": 2, "Networking": 1}
    assert stats["assets_by_condition"] == {"damaged": 1, "good": 2}


def test_assets_grouped_by_category_including_uncategorized(client: TestClient) -> None:
    category = make_category(client, name="Computer")
    make_asset(client, name="A", asset_tag="A1", category_id=category["id"])
    make_asset(client, name="B", asset_tag="B1", category_id=category["id"])
    make_asset(client, name="C", asset_tag="C1")

    stats = client.get(API).json()
    assert stats["assets_by_category"]["Computer"] == 2
    assert stats["assets_by_category"]["Uncategorized"] == 1


def test_assets_grouped_by_condition(client: TestClient) -> None:
    make_asset(client, name="A", asset_tag="A1", condition="good")
    make_asset(client, name="B", asset_tag="B1", condition="good")
    make_asset(client, name="C", asset_tag="C1", condition="damaged")
    make_asset(client, name="D", asset_tag="D1", condition="new")

    stats = client.get(API).json()
    assert stats["assets_by_condition"] == {"damaged": 1, "good": 2, "new": 1}
