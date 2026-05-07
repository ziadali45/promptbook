"""Ticket exchanges: moving a sale between performances."""

from __future__ import annotations

import sqlite3

from tests.conftest import act, make_performance, refuses

from promptbook.performances import get_performance, schedule_performance, set_performance_status
from promptbook.ticket_exchanges import exchange_summary, exchange_tickets
from promptbook.ticketing import create_ticket_type, get_sale, sell_tickets


def test_exchange_tickets(db: sqlite3.Connection) -> None:
    exchange_production, exchange_performance = make_performance(db)
    first = get_performance(db, exchange_performance)
    second = act(
        schedule_performance,
        db,
        exchange_production,
        first.venue_id,
        performance_on="2027-03-02",
        starts_at="19:30",
        doors_at="19:00",
    )
    act(set_performance_status, db, exchange_performance, status="on_sale")
    standard = act(
        create_ticket_type,
        db,
        exchange_performance,
        code="STD",
        name="Standard",
        price_cents="20.00",
    )
    sale = act(
        sell_tickets,
        db,
        exchange_performance,
        standard.id,
        sold_on="2027-02-01",
        quantity=2,
    )
    refuses(
        "exchange_same_performance",
        exchange_tickets,
        db,
        sale.id,
        exchange_performance,
        exchanged_on="2027-02-10",
    )
    exchange = act(
        exchange_tickets,
        db,
        sale.id,
        second.id,
        exchanged_on="2027-02-10",
        fee_cents="3.00",
    )
    assert exchange.seats == 2
    assert get_sale(db, sale.id).status == "exchanged"
    summary = exchange_summary(db, exchange_production)
    assert summary["exchanges"] == 1
    assert summary["fees_cents"] == 300
