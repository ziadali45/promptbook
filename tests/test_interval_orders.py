"""Interval orders: place, settle, unclaimed waste."""

from __future__ import annotations

import sqlite3

from tests.conftest import act, make_performance, refuses

from promptbook.interval_orders import (
    interval_order_summary,
    place_interval_order,
    settle_interval_order,
)


def test_interval_order_summary(db: sqlite3.Connection) -> None:
    _, interval_performance = make_performance(db)
    first = act(
        place_interval_order,
        db,
        interval_performance,
        customer="Ana",
        items="2 red wine",
        total_cents="18.00",
    )
    second = act(
        place_interval_order,
        db,
        interval_performance,
        customer="Ben",
        items="1 lager",
        total_cents=600,
    )
    act(settle_interval_order, db, first.id, collected=True)
    act(settle_interval_order, db, second.id, collected=False)
    refuses("interval_order_closed", settle_interval_order, db, first.id)
    summary = interval_order_summary(db, interval_performance)
    assert summary["orders"] == 2
    assert summary["takings_cents"] == 2400
    assert summary["waste_cents"] == 600
    assert summary["unclaimed_bp"] == 5000
