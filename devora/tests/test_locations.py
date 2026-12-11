"""Location management tests."""

from __future__ import annotations

from fastapi.testclient import TestClient

from tests.conftest import make_asset, make_location

API = "/api/v1/locations"


def test_create_location(client: TestClient) -> None:
    response = client.post(API, json={"name": "Lab A", "description": "Science lab"})
    assert response.status_code == 201, response.text
    body = response.json()
    assert body["id"] >= 1
    assert body["name"] == "Lab A"
    assert body["description"] == "Science lab"


def test_list_locations(client: TestClient) -> None:
    make_location(client, name="Lab A")
    make_location(client, name="Office 1")
    make_location(client, name="IT Department")

    response = client.get(API)
    assert response.status_code == 200
    names = {loc["name"] for loc in response.json()}
    assert {"Lab A", "Office 1", "IT Department"} <= names


def test_duplicate_location_rejected(client: TestClient) -> None:
    make_location(client, name="Lab A")
    assert client.post(API, json={"name": "Lab A"}).status_code == 409


def test_validation(client: TestClient) -> None:
    assert client.post(API, json={"name": ""}).status_code == 422
    assert client.post(API, json={}).status_code == 422


def test_assign_asset_to_location_and_view_assets(client: TestClient) -> None:
    location = make_location(client, name="Lab A")
    asset1 = make_asset(client, name="Computer", asset_tag="CMP-1", location_id=location["id"])
    asset2 = make_asset(client, name="Projector", asset_tag="PRJ-1")

    listing = client.get(f"{API}/{location['id']}/assets")
    assert listing.status_code == 200
    tags = {a["asset_tag"] for a in listing.json()}
    assert asset1["asset_tag"] in tags
    assert asset2["asset_tag"] not in tags

    assign = client.post(f"{API}/{location['id']}/assets/{asset2['id']}")
    assert assign.status_code == 200, assign.text
    assert assign.json()["location_id"] == location["id"]

    listing2 = client.get(f"{API}/{location['id']}/assets").json()
    tags2 = {a["asset_tag"] for a in listing2}
    assert asset2["asset_tag"] in tags2

    # update an asset's location directly through asset update
    other = make_location(client, name="Office 1")
    moved = client.put(f"/api/v1/assets/{asset1['id']}", json={"location_id": other["id"]})
    assert moved.status_code == 200
    assert moved.json()["location_id"] == other["id"]


def test_assign_to_missing_location_or_asset(client: TestClient) -> None:
    location = make_location(client, name="Lab A")
    asset = make_asset(client, name="Computer", asset_tag="CMP-1")

    assert client.post(f"{API}/9999/assets/{asset['id']}").status_code == 404
    assert client.post(f"{API}/{location['id']}/assets/9999").status_code == 404
    assert client.get(f"{API}/9999/assets").status_code == 404
    assert client.get(f"{API}/9999").status_code == 404
