"""Terminal demonstration: Class, Object, and Access Modifiers in Python.

Run from the project root (no PostgreSQL or FastAPI required)::

    python -m app.oop_demo.demo

Output sections
---------------
1. Class demonstration
2. Multiple object creation
3. Public attribute access
4. Protected attribute access
5. Private attribute access through a method
6. Private name mangling demonstration
7. Updating asset condition
8. Final asset information
"""

from __future__ import annotations

from app.oop_demo.asset_oop import Asset


def heading(title: str) -> None:
    """Print a clearly separated section heading."""
    print()
    print(title)
    print("=" * len(title))


def rule() -> None:
    print("-" * 60)


def main() -> None:
    # ------------------------------------------------------------------
    # 1. Class demonstration
    # ------------------------------------------------------------------
    heading("1. Class demonstration")
    print("Class name        : Asset")
    print("Constructor       : Asset(name, condition='good', asset_id=None)")
    print("Public attribute  : name")
    print("Protected attr    : _condition   (single underscore, convention only)")
    print("Private attr      : __asset_id   (double underscore, name mangling)")
    print("Public methods    : display_info(), update_condition(), get_asset_id()")
    print()
    print("Python access modifiers are NOT strictly enforced like Java.")
    print(" - public     : accessible anywhere")
    print(" - _protected : convention; Python still permits access")
    print(" - __private  : name-mangled (_Asset__asset_id); still reachable")
    print("                under the mangled name, just protected against")
    print("                accidental collisions; use get_asset_id() instead.")
    rule()

    # ------------------------------------------------------------------
    # 2. Multiple object creation
    # ------------------------------------------------------------------
    heading("2. Multiple object creation")
    computer = Asset(name="Computer", condition="new")
    projector = Asset(name="Projector", condition="good")
    router = Asset(name="Router", condition="fair")

    print("computer = Asset(name='Computer', condition='new')")
    print("projector = Asset(name='Projector', condition='good')")
    print("router   = Asset(name='Router',   condition='fair')")
    print()
    print("Objects created:", len([computer, projector, router]))
    print("computer id :", computer.get_asset_id())
    print("projector id:", projector.get_asset_id())
    print("router id   :", router.get_asset_id())
    print()
    print("Each object keeps independent data; changing one does not affect others.")

    # ------------------------------------------------------------------
    # 3. Public attribute access
    # ------------------------------------------------------------------
    heading("3. Public attribute access")
    print("computer.name            ->", computer.name)
    print("projector.name           ->", projector.name)
    print("router.name              ->", router.name)
    print()
    print("Setting computer.name = 'Office Computer'  (public write allowed)")
    computer.name = "Office Computer"
    print("computer.name            ->", computer.name)
    print("projector.name unchanged ->", projector.name)
    print("router.name unchanged    ->", router.name)

    # ------------------------------------------------------------------
    # 4. Protected attribute access
    # ------------------------------------------------------------------
    heading("4. Protected attribute access")
    print("Python has no strict 'protected'; single leading underscore is a")
    print("convention that reads as 'internal use'. Python still permits access.")
    print()
    print("computer._condition      ->", computer._condition)
    print("projector._condition     ->", projector._condition)
    print("router._condition        ->", router._condition)
    print()
    print("Reading projector._condition works in Python, but well-behaved code")
    print("outside the class/subclass should use update_condition() instead.")

    # ------------------------------------------------------------------
    # 5. Private attribute access through a method
    # ------------------------------------------------------------------
    heading("5. Private attribute access through a method")
    print("computer.get_asset_id()  ->", computer.get_asset_id())
    print("projector.get_asset_id() ->", projector.get_asset_id())
    print("router.get_asset_id()    ->", router.get_asset_id())
    print()
    print("Inside the class, __asset_id is accessed as self.__asset_id;")
    print("Python rewrites it to self._Asset__asset_id.")
    print("Outside the class, prefer the public method get_asset_id().")
    print()
    print("--- display_info() output for each object ---")
    for asset in (computer, projector, router):
        print()
        print(asset.display_info())

    # ------------------------------------------------------------------
    # 6. Private name mangling demonstration
    # ------------------------------------------------------------------
    heading("6. Private name mangling demonstration")
    print("Attribute name written in source : __asset_id")
    print("Name stored in instance __dict__ : _Asset__asset_id")
    print("Mangled key check                :", Asset.mangled_attribute_name())
    print()
    print("computer.__dict__ ->", computer.__dict__)
    print()

    print("a) computer.__asset_id   (plain private name)")
    try:
        print(computer.__asset_id)  # type: ignore[attr-defined]  # noqa
    except AttributeError as exc:
        print("   AttributeError:", exc)
    print()
    print("   Reason: inside this class body __asset_id is mangled; OUTSIDE")
    print("   the class, __asset_id was never created under that name.")
    print()

    print("b) computer._Asset__asset_id   (mangled name)")
    print("   value ->", computer._Asset__asset_id)  # noqa: SLF001
    print()
    print("   Name mangling avoids accidental name collisions; it does NOT")
    print("   enforce real privacy. Any code can read/write _Asset__asset_id.")
    print("   (That is why we offer get_asset_id() as the supported API.)")

    # ------------------------------------------------------------------
    # 7. Updating asset condition
    # ------------------------------------------------------------------
    heading("7. Updating asset condition")
    print("Before update_condition():")
    print("computer._condition  ->", computer._condition)
    print("projector._condition ->", projector._condition)
    print("router._condition    ->", router._condition)
    print()
    print("computer.update_condition('excellent')")
    print("projector.update_condition('needs_repair')")
    computer.update_condition("excellent")
    projector.update_condition("needs_repair")
    print()
    print("After update_condition():")
    print("computer._condition  ->", computer._condition)
    print("projector._condition ->", projector._condition)
    print("router._condition    ->", router._condition, "(unchanged - independent object)")

    # ------------------------------------------------------------------
    # 8. Final asset information
    # ------------------------------------------------------------------
    heading("8. Final asset information")
    for asset in (computer, projector, router):
        print()
        print(asset.display_info())
        print()


if __name__ == "__main__":
    main()
