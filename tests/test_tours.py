"""Tours, stops, settlement, and tour costs."""

from __future__ import annotations

import sqlite3

from conftest import act, make_production, raises_code
from promptbook.tours import create_stop, create_tour, tour_settlement


def test_tour_settlement_and_costs(db: sqlite3.Connection) -> None:
    production = make_production(db)
    tour = act(
        create_tour,
        db,
        production.id,
        code="TOUR-SPRING",
        name="Spring tour",
        starts_on="2027-04-01",
    )
    act(
        create_stop,
        db,
        tour.id,
        arrives_on="2027-04-02",
        departs_on="2027-04-04",
        city="Leeds",
        guarantee_cents="2000.00",
        split_bp=7000,
        box_office_cents="4000.00",
    )
    with raises_code("tour_stop_overlap"):
        act(create_stop, db, tour.id, arrives_on="2027-04-04", departs_on="2027-04-06", city="York")
    settlement = tour_settlement(db, tour.id)
    assert settlement[0]["split_cents"] == 280000
    assert settlement[0]["due_cents"] == 280000
