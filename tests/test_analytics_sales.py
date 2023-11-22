"""Box-office analytics reports."""

from __future__ import annotations

import sqlite3

from conftest import make_performance, raises_code, seed_row
from promptbook.analytics_sales import capacity_by_production


def _sale(db: sqlite3.Connection, perf: int, qty: int, status: str = "confirmed") -> None:
    kind = seed_row(db, "ticket_types", performance_id=perf, code=f"T{qty}{status}", name="Seat")
    seed_row(
        db,
        "ticket_sales",
        performance_id=perf,
        ticket_type_id=kind,
        quantity=qty,
        total_cents=qty * 1000,
        status=status,
        sold_on="2027-02-20",
    )


def test_capacity_fill_share(db: sqlite3.Connection) -> None:
    production, perf = make_performance(db, capacity=10)
    _sale(db, perf, 4)
    _sale(db, perf, 3, status="refunded")
    rows = capacity_by_production(db, since="2027-03-01", until="2027-03-31")
    assert rows[0]["production_id"] == production
    assert rows[0]["seats_offered"] == 10
    assert rows[0]["seats_sold"] == 4
    assert rows[0]["fill_bp"] == 4000
    assert capacity_by_production(db, since="2027-04-01", until="2027-04-30") == []
    with raises_code("window_inverted"):
        capacity_by_production(db, since="2027-03-31", until="2027-03-01")
