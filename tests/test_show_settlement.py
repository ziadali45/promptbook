"""Show settlement depth: gross, royalty, break-even."""

from __future__ import annotations

import sqlite3

from conftest import act, make_performance
from promptbook.finance_reports import production_gross
from promptbook.performances import set_performance_status
from promptbook.ticketing import create_ticket_type, sell_tickets


def test_production_gross(db: sqlite3.Connection) -> None:
    production_id, performance_id = make_performance(db)
    act(set_performance_status, db, performance_id, status="on_sale")
    standard = act(
        create_ticket_type,
        db,
        performance_id,
        code="STD",
        name="Standard",
        price_cents="25.00",
    )
    act(sell_tickets, db, performance_id, standard.id, sold_on="2027-02-01", quantity=3)
    gross = production_gross(db, production_id)
    assert gross["gross_cents"] == 7500
    assert gross["tickets_sold"] == 3
    assert gross["performances"] == 1
