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


def test_holds_cannot_pass_section_capacity(db: sqlite3.Connection) -> None:
    stalls_id, performance_id = _stalls(db)
    school_hold = act(
        place_hold, db, stalls_id, performance_id=performance_id,
        holder="School Group", seats=7, held_on="2027-02-01",
    )
    assert school_hold.status == "held"
    with raises_code("section_overheld"):
        act(
            place_hold, db, stalls_id, performance_id=performance_id,
            holder="Late Group", seats=4, held_on="2027-02-02",
        )
    act(set_hold_status, db, school_hold.id, status="released")
    late_hold = act(
        place_hold, db, stalls_id, performance_id=performance_id,
        holder="Late Group", seats=4, held_on="2027-02-02",
    )
    assert late_hold.seats == 4
    with raises_code("section_overheld"):
        act(set_hold_status, db, school_hold.id, status="held")
    assert len(list_holds(db, stalls_id).items) == 2
