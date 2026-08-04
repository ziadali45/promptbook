"""Seat upgrades: section moves, fees, reversal."""

from __future__ import annotations

import sqlite3

from tests.conftest import act, make_performance, refuses

from promptbook.performances import set_performance_status
from promptbook.seat_upgrades import (
    reverse_seat_upgrade,
    seat_upgrade_summary,
    upgrade_seats,
)
from promptbook.ticketing import create_ticket_type, sell_tickets


def test_seat_upgrade_summary(db: sqlite3.Connection) -> None:
    _, upgrade_performance = make_performance(db)
    act(set_performance_status, db, upgrade_performance, status="on_sale")
    balcony = act(
        create_ticket_type,
        db,
        upgrade_performance,
        code="BALC",
        name="Balcony",
        price_cents="20.00",
    )
    booking = act(
        sell_tickets,
