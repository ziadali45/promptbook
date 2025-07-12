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


def test_royalty_accrual(db: sqlite3.Connection) -> None:
    from promptbook.finance_reports import royalty_accrual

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
    act(sell_tickets, db, performance_id, standard.id, sold_on="2027-02-01", quantity=4)
    accrual = royalty_accrual(db, production_id, royalty_bp=800)
    assert accrual["gross_cents"] == 10000
    assert accrual["royalty_cents"] == 800
    assert accrual["net_after_royalty_cents"] == 9200


def test_break_even_seats(db: sqlite3.Connection) -> None:
    from promptbook.finance_reports import break_even_seats

    production_id, performance_id = make_performance(db)
    act(set_performance_status, db, performance_id, status="on_sale")
    standard = act(
        create_ticket_type,
        db,
        performance_id,
        code="STD",
        name="Standard",
        price_cents="20.00",
    )
    act(sell_tickets, db, performance_id, standard.id, sold_on="2027-02-01", quantity=2)
    result = break_even_seats(db, production_id, cost_cents=10000)
    assert result["average_price_cents"] == 2000
    assert result["break_even_seats"] == 5
    assert result["covered"] is False


def test_weekly_gross(db: sqlite3.Connection) -> None:
    from promptbook.finance_reports import weekly_gross

    production_id, performance_id = make_performance(db)
    act(set_performance_status, db, performance_id, status="on_sale")
    standard = act(
        create_ticket_type,
        db,
        performance_id,
        code="STD",
        name="Standard",
        price_cents="20.00",
    )
    act(sell_tickets, db, performance_id, standard.id, sold_on="2027-02-01", quantity=3)
    weeks = weekly_gross(db, production_id)
    assert len(weeks) == 1
    assert weeks[0]["gross_cents"] == 6000
    assert weeks[0]["tickets_sold"] == 3


def test_performance_settlement(db: sqlite3.Connection) -> None:
    from promptbook.finance_reports import performance_settlement

    _production_id, performance_id = make_performance(db)
    act(set_performance_status, db, performance_id, status="on_sale")
    standard = act(
        create_ticket_type,
        db,
        performance_id,
        code="STD",
        name="Standard",
        price_cents="20.00",
    )
    act(sell_tickets, db, performance_id, standard.id, sold_on="2027-02-01", quantity=5)
    settled = performance_settlement(db, performance_id, royalty_bp=1000, venue_hire_cents=3000)
    assert settled["gross_cents"] == 10000
    assert settled["royalty_cents"] == 1000
    assert settled["net_cents"] == 6000
