"""Show settlement depth: gross, royalty, break-even."""

from __future__ import annotations

import sqlite3

from conftest import act, make_performance
from promptbook.finance_reports import (
    break_even_seats,
    performance_settlement,
    production_gross,
    royalty_accrual,
    weekly_gross,
)
from promptbook.performances import set_performance_status
from promptbook.ticketing import create_ticket_type, sell_tickets


def _sold_show(db: sqlite3.Connection, *, price: str, quantity: int) -> tuple[int, int]:
    """One on-sale performance with a single confirmed sale."""
    settle_production, settle_performance = make_performance(db)
    act(set_performance_status, db, settle_performance, status="on_sale")
    standard = act(
        create_ticket_type,
        db,
        settle_performance,
        code="STD",
        name="Standard",
        price_cents=price,
    )
    act(
        sell_tickets,
        db,
        settle_performance,
        standard.id,
        sold_on="2027-02-01",
        quantity=quantity,
    )
    return settle_production, settle_performance


def test_production_gross(db: sqlite3.Connection) -> None:
    settle_production, _settle_performance = _sold_show(db, price="25.00", quantity=3)
    gross = production_gross(db, settle_production)
    assert gross["gross_cents"] == 7500
    assert gross["tickets_sold"] == 3
    assert gross["performances"] == 1


def test_royalty_accrual(db: sqlite3.Connection) -> None:
    settle_production, _settle_performance = _sold_show(db, price="25.00", quantity=4)
    accrual = royalty_accrual(db, settle_production, royalty_bp=800)
    assert accrual["gross_cents"] == 10000
    assert accrual["royalty_cents"] == 800
    assert accrual["net_after_royalty_cents"] == 9200


def test_break_even_seats(db: sqlite3.Connection) -> None:
    settle_production, _settle_performance = _sold_show(db, price="20.00", quantity=2)
    result = break_even_seats(db, settle_production, cost_cents=10000)
    assert result["average_price_cents"] == 2000
    assert result["break_even_seats"] == 5
    assert result["covered"] is False


def test_weekly_gross(db: sqlite3.Connection) -> None:
    settle_production, _settle_performance = _sold_show(db, price="20.00", quantity=3)
    weeks = weekly_gross(db, settle_production)
    assert len(weeks) == 1
    assert weeks[0]["gross_cents"] == 6000
    assert weeks[0]["tickets_sold"] == 3


def test_performance_settlement(db: sqlite3.Connection) -> None:
    _settle_production, settle_performance = _sold_show(db, price="20.00", quantity=5)
    settled = performance_settlement(db, settle_performance, royalty_bp=1000, venue_hire_cents=3000)
    assert settled["gross_cents"] == 10000
    assert settled["royalty_cents"] == 1000
    assert settled["net_cents"] == 6000


def test_advance_vs_door(db: sqlite3.Connection) -> None:
    from promptbook.finance_reports import advance_vs_door

    settle_production, _settle_performance = _sold_show(db, price="20.00", quantity=3)
    split = advance_vs_door(db, settle_production)
    assert split["advance_cents"] == 6000
    assert split["door_cents"] == 0
    assert split["advance_bp"] == 10000


def test_refund_liability(db: sqlite3.Connection) -> None:
    from promptbook.finance_reports import refund_liability

    _hamlet_id, evening_id = _sold_show(db, price="20.00", quantity=2)
    act(set_performance_status, db, evening_id, status="cancelled")
    liability = refund_liability(db)
    assert liability["liability_cents"] == 4000
    assert liability["tickets"] == 2


def test_production_cash_position(db: sqlite3.Connection) -> None:
    from promptbook.finance_reports import production_cash_position

    settle_production, _settle_performance = _sold_show(db, price="25.00", quantity=3)
    position = production_cash_position(db, settle_production)
    assert position["gross_cents"] > 0
    assert position["refund_liability_cents"] == 0
    assert position["net_position_cents"] == (
        position["gross_cents"] - position["payables_cents"] - position["budget_forecast_cents"]
    )
