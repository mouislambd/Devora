"""Tests for the standalone teaching `Asset` class: class, object, access modifiers."""

from __future__ import annotations

import pytest

from app.oop_demo.asset_oop import Asset


def test_class_and_object_creation() -> None:
    computer = Asset(name="Computer", condition="new", asset_id=101)
    assert isinstance(computer, Asset)
    assert computer.name == "Computer"
    assert computer._condition == "new"
    assert computer.get_asset_id() == 101


def test_multiple_object_creation_and_independent_data() -> None:
    computer = Asset(name="Computer", condition="new")
    projector = Asset(name="Projector", condition="good")
    router = Asset(name="Router", condition="fair")

    assert len({computer.get_asset_id(), projector.get_asset_id(), router.get_asset_id()}) == 3

    computer.name = "Office Computer"
    computer.update_condition("excellent")

    assert projector.name == "Projector"
    assert router.name == "Router"
    assert projector._condition == "good"
    assert router._condition == "fair"
    assert computer._condition == "excellent"
    assert computer.name != projector.name != router.name


def test_public_attribute_access() -> None:
    asset = Asset(name="Projector")
    # read + write public attribute from outside the class
    assert asset.name == "Projector"
    asset.name = "Conference Projector"
    assert asset.name == "Conference Projector"


def test_protected_attribute_access_underscore_convention() -> None:
    asset = Asset(name="Router", condition="fair")
    # Python allows this; `_condition` is protected by CONVENTION, not enforcement.
    assert asset._condition == "fair"
    asset._condition = "good"  # works in Python; discouraged outside class/subclass
    assert asset._condition == "good"


def test_private_attribute_access_through_public_method() -> None:
    asset = Asset(name="Computer", asset_id=42)
    assert asset.get_asset_id() == 42


def test_private_attribute_not_exposed_under_plain_name() -> None:
    asset = Asset(name="Computer", asset_id=7)
    with pytest.raises(AttributeError):
        getattr(asset, "__asset_id")


def test_private_name_mangling() -> None:
    asset = Asset(name="Computer", asset_id=99)
    # Python renames `__asset_id` -> `_Asset__asset_id` inside class body.
    assert "__asset_id" not in asset.__dict__
    assert "_Asset__asset_id" in asset.__dict__
    assert asset._Asset__asset_id == 99  # noqa: SLF001
    assert asset._Asset__asset_id == asset.get_asset_id()  # noqa: SLF001
    assert Asset.mangled_attribute_name() == "_Asset__asset_id"
    # Name mangling is NOT strict privacy: mangled name is still reachable.
    asset._Asset__asset_id = 123  # noqa: SLF001
    assert asset.get_asset_id() == 123


def test_update_condition() -> None:
    asset = Asset(name="Computer", condition="good")
    asset.update_condition("damaged")
    assert asset._condition == "damaged"
    asset.update_condition("repaired")
    assert asset._condition == "repaired"

    with pytest.raises(ValueError):
        asset.update_condition("   ")
    with pytest.raises(ValueError):
        asset.update_condition("")


def test_display_info_and_final_information() -> None:
    asset = Asset(name="Router", condition="good", asset_id=5)
    info = asset.display_info()
    assert "Router" in info
    assert "good" in info
    assert "5" in info
    asset.update_condition("excellent")
    final = asset.display_info()
    assert "excellent" in final
    assert "Condition: excellent" in final
    assert "Name     : Router" in final
    assert "Asset ID : 5" in final
