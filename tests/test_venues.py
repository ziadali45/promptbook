"""Venues, bookings, and blackouts."""

from __future__ import annotations

import sqlite3

from conftest import ACTOR, NOW, act, make_production, raises_code
from promptbook.venue_bookings import (
    add_blackout,
    book_venue,
    bookings_between,
    get_booking,
    list_blackouts,
    list_bookings,
    set_booking_status,
    venue_utilisation,
)
from promptbook.venues import (
    Venue,
    capacity_summary,
    create_venue,
    get_venue,
    list_venues,
    set_venue_active,
    update_venue,
    venues_fitting,
)


def make_venue(conn: sqlite3.Connection, **overrides: object) -> Venue:
    values: dict[str, object] = {
        "code": "VEN-GRAND",
        "name": "Grand Theatre",
        "city": "Northbridge",
        "capacity": 450,
        "stage_width_cm": 1200,
        "stage_depth_cm": 900,
        "hire_cost_cents": "1800.00",
    }
    values.update(overrides)
    return create_venue(conn, actor=ACTOR, now=NOW, **values)


def test_venue_register(db: sqlite3.Connection) -> None:
    venue = make_venue(db)
    assert get_venue(db, venue.id).capacity == 450
    assert get_venue(db, venue.id).hire_cost_cents == 180000
    assert list_venues(db).total == 1
    with raises_code("venue_exists"):
        make_venue(db)
    act(update_venue, db, venue.id, capacity=500)
    assert capacity_summary(db)[0]["capacity"] == 500
    assert venues_fitting(db, min_capacity=400, min_width_cm=1000)
    assert venues_fitting(db, min_capacity=600) == []
    act(set_venue_active, db, venue.id, active=False)
    assert capacity_summary(db) == []
