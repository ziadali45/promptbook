"""Price changes: applying, reverting, movement summary."""

from __future__ import annotations

import sqlite3

from tests.conftest import act, make_performance, refuses

from promptbook.performances import set_performance_status
from promptbook.price_changes import (
    change_ticket_price,
    price_change_summary,
    revert_price_change,
)
from promptbook.ticketing import create_ticket_type, get_ticket_type


def test_price_change_summary(db: sqlite3.Connection) -> None:
    _, pricing_performance = make_performance(db)
    act(set_performance_status, db, pricing_performance, status="on_sale")
    circle = act(
        create_ticket_type,
        db,
        pricing_performance,
        code="CIRCLE",
        name="Circle",
        price_cents="30.00",
    )
    refuses(
        "price_unchanged",
        change_ticket_price,
        db,
