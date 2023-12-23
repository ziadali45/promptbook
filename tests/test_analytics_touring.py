"""Touring analytics reports."""

from __future__ import annotations

import sqlite3

from conftest import make_production, seed_row
from promptbook.analytics_touring import tour_stop_economics


def test_tour_stop_economics(db: sqlite3.Connection) -> None:
    production = make_production(db)
    tour = seed_row(db, "tours", production_id=production.id, code="TOUR-1", name="Spring")
    seed_row(
        db,
        "tour_stops",
        tour_id=tour,
        city="Leeds",
        arrives_on="2027-04-01",
        departs_on="2027-04-03",
        guarantee_cents=10000,
        split_bp=5000,
        box_office_cents=30000,
        status="planned",
    )
    rows = tour_stop_economics(db)
    assert rows[0]["company_share_cents"] == 15000
    assert rows[0]["guarantee_bp"] == 3333
