"""Standalone Object-Oriented Programming demonstration for the DEVORA project.

This module intentionally has no dependency on FastAPI, SQLAlchemy, Pydantic,
PostgreSQL, or any other backend infrastructure.  Run it with::

    python -m app.oop_demo.demo

A note on Python access modifiers
---------------------------------
Python does **not** strictly enforce access modifiers the way languages such
as Java or C++ do.  The underscore conventions are agreements between
developers, not hard security boundaries:

* ``name``          -- *public*: anyone may read or write it.
* ``_condition``    -- *protected*: by convention, only the class and its
                       subclasses should touch it; Python still allows
                       external access.
* ``__asset_id``    -- *private-like*: Python applies *name mangling*, renaming
                       the attribute to ``_Asset__asset_id`` inside the class
                       body.  This prevents accidental name collisions, but it
                       does **not** make the attribute truly inaccessible;
                       ``obj._Asset__asset_id`` still works.

The intended way to read the private asset ID from outside the class is the
public accessor :meth:`Asset.get_asset_id`.
"""

from __future__ import annotations

from itertools import count
from typing import Any


class Asset:
    """A single physical asset.

    This class is the teaching model.  The DEVORA backend persists assets in
    PostgreSQL through SQLAlchemy; this class shows plain object-oriented
    Python: classes, objects, public/protected/private-like attributes,
    encapsulation, and methods.

    Future OOP extensions (not required today) could add::

        class Computer(Asset): ...      # inheritance
        class Projector(Asset): ...    # inheritance
            def display_info(...): ... # polymorphism (override)

    and an abstract base class / ``Protocol`` for abstraction.

    Class attribute ``_id_counter`` hands out independent asset IDs; every
    *instance* keeps its own independent values for ``name``, ``_condition``
    and ``__asset_id``.
    """

    _id_counter = count(1)

    def __init__(self, name: str, condition: str = "good", asset_id: int | None = None) -> None:
        # ------------------------- public attribute -------------------------
        self.name: str = name

        # ----------------------- protected attribute -----------------------
        # Single leading underscore = "internal use" convention.  Python does
        # not block access; subclasses are expected to use it, outsiders
        # *should not*.
        self._condition: str = condition

        # ------------------------- private attribute -----------------------
        # Double leading underscore = name mangling.  Inside the class body,
        # ``self.__asset_id`` is stored as ``self._Asset__asset_id``.  It is
        # *not* strictly inaccessible from outside; there is no Java-style
        # ``private`` enforcement in Python.
        if asset_id is None:
            asset_id = next(Asset._id_counter)
        self.__asset_id: int = asset_id

    # ------------------------------------------------------------------
    # Public methods
    # ------------------------------------------------------------------
    def display_info(self) -> str:
        """Return a readable summary of this asset."""
        return (
            f"Asset ID : {self.__asset_id}\n"
            f"Name     : {self.name}\n"
            f"Condition: {self._condition}"
        )

    def update_condition(self, new_condition: str) -> None:
        """Update the asset's condition (protected attribute)."""
        if not isinstance(new_condition, str) or not new_condition.strip():
            raise ValueError("condition must be a non-empty string")
        self._condition = new_condition.strip()

    def get_asset_id(self) -> int:
        """Public accessor for the private ``__asset_id`` attribute."""
        return self.__asset_id

    # ------------------------------------------------------------------
    # Helpers
    # ------------------------------------------------------------------
    def __repr__(self) -> str:  # pragma: no cover - convenience only
        return f"Asset(name={self.name!r}, condition={self._condition!r}, asset_id={self.__asset_id!r})"

    @staticmethod
    def mangled_attribute_name() -> str:
        """Name Python uses in ``__dict__`` for the private attribute."""
        return "_Asset__asset_id"

    def snapshot(self) -> dict[str, Any]:
        """Return instance data (name mangling means ``__asset_id`` is stored renamed)."""
        return dict(self.__dict__)
