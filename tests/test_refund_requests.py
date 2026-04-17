"""Refund requests: caps, decisions, liability."""

from __future__ import annotations

import sqlite3

from tests.conftest import act, make_performance, refuses

from promptbook.performances import set_performance_status
from promptbook.refund_requests import (
    decide_refund,
    pay_refund,
    refund_liability,
    request_refund,
)
from promptbook.ticketing import create_ticket_type, sell_tickets


def test_refund_liability(db: sqlite3.Connection) -> None:
    _, refund_performance = make_performance(db)
    act(set_performance_status, db, refund_performance, status="on_sale")
    stalls = act(
        create_ticket_type,
        db,
        refund_performance,
        code="STALLS",
        name="Stalls",
        price_cents="25.00",
    )
    booking = act(
        sell_tickets,
        db,
        refund_performance,
        stalls.id,
        sold_on="2027-02-01",
        quantity=4,
    )
    refuses(
        "refund_seats",
        request_refund,
