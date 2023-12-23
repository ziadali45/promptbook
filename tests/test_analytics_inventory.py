"""Inventory analytics reports."""

from __future__ import annotations

import sqlite3

from conftest import make_production, seed_row
from promptbook.analytics_inventory import prop_utilisation


def test_prop_utilisation(db: sqlite3.Connection) -> None:
    production = make_production(db)
    chairs = seed_row(
        db, "props", code="PROP-CHAIR", name="Chair", category="furniture", quantity=10
    )
    seed_row(
        db,
        "prop_assignments",
        prop_id=chairs,
        production_id=production.id,
        quantity=4,
        status="checked_out",
    )
    seed_row(
        db,
        "prop_assignments",
        prop_id=chairs,
        production_id=production.id,
        quantity=9,
        status="returned",
    )
    rows = prop_utilisation(db)
    assert rows[0]["owned"] == 10
    assert rows[0]["committed"] == 4
    assert rows[0]["utilisation_bp"] == 4000
    assert rows[0]["free"] == 6
