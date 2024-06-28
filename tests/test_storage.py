"""Storage units and stored items."""

from __future__ import annotations

import sqlite3

from conftest import act, make_production, raises_code
from promptbook.storage import (
    create_unit,
    list_items,
    production_storage,
    set_item_status,
    store_item,
    unit_summary,
)


def test_store_and_remove_items(db: sqlite3.Connection) -> None:
    show = make_production(db, code="PROD-STORE", title="Stored Show")
    unit = act(
        create_unit,
        db,
        code="STORE-A",
        name="Unit A",
        location="Depot",
        capacity_items=10,
        monthly_cost_cents=40000,
    )
    flats = act(
        store_item,
        db,
        unit.id,
        label="Backdrop flats",
        quantity=6,
        stored_on="2027-04-01",
        production_id=show.id,
    )
    assert flats.status == "stored"
    with raises_code("storage_unit_full"):
        act(store_item, db, unit.id, label="More flats", quantity=5, stored_on="2027-04-02")
    with raises_code("item_removal_date_required"):
        act(set_item_status, db, flats.id, status="removed")
    removed = act(set_item_status, db, flats.id, status="removed", removed_on="2027-05-01")
    assert removed.removed_on == "2027-05-01"
    summary = unit_summary(db)
    assert summary[0]["held_items"] == 0
    assert production_storage(db, show.id)[0]["label"] == "Backdrop flats"
    assert len(list_items(db, unit.id).items) == 1
