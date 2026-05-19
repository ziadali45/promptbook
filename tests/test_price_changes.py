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
        circle.id,
        changed_on="2027-02-10",
        new_price_cents=3000,
    )
    rise = act(
        change_ticket_price,
        db,
        circle.id,
        changed_on="2027-02-10",
        new_price_cents=3600,
        reason="dynamic",
    )
    assert rise.old_price_cents == 3000
    assert get_ticket_type(db, circle.id).price_cents == 3600
    summary = price_change_summary(db)
    assert summary["rises"] == 1
    assert summary["net_movement_cents"] == 600
    assert summary["rise_share_bp"] == 10000
    act(revert_price_change, db, rise.id)
    assert get_ticket_type(db, circle.id).price_cents == 3000
    refuses("price_reverted", revert_price_change, db, rise.id)
