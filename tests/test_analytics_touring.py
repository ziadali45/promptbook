"""Touring analytics reports."""

from __future__ import annotations

import sqlite3

from conftest import make_production, seed_row
from promptbook.analytics_touring import tour_stop_economics, travel_cost_by_mode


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


def test_travel_cost_by_mode(db: sqlite3.Connection) -> None:
    production = make_production(db)
    tour = seed_row(db, "tours", production_id=production.id, code="TOUR-2", name="Autumn")
    seed_row(
        db,
        "travel_legs",
        tour_id=tour,
        from_place="Home",
        to_place="Leeds",
        mode="coach",
        departs_on="2027-04-01",
        passengers=20,
        cost_cents=10000,
        status="booked",
    )
    rows = travel_cost_by_mode(db, since="2027-04-01", until="2027-04-30")
    assert rows[0]["cost_per_passenger_cents"] == 500
    assert rows[0]["legs"] == 1
