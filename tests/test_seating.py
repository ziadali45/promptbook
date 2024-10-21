"""Seat sections and holds."""

from __future__ import annotations

import sqlite3

from conftest import CliRunner, act, make_performance, raises_code
from promptbook.seating import (
    create_section,
    holds_expiring,
    list_holds,
    place_hold,
    section_availability,
    set_hold_status,
)
from promptbook.venues import create_venue


def _stalls(conn: sqlite3.Connection) -> tuple[int, int]:
    _production_id, performance_id = make_performance(conn, capacity=40)
    venue_rows = conn.execute("SELECT venue_id FROM performances").fetchone()
    stalls = act(
        create_section,
        conn,
        venue_id=int(venue_rows[0]),
        code="SEC-STALLS",
        name="Stalls",
        capacity=10,
        price_cents=2500,
    )
    return stalls.id, performance_id
