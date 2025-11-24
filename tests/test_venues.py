"""Venues, bookings, and blackouts."""

from __future__ import annotations

import sqlite3

from conftest import ACTOR, NOW, act, raises_code
from promptbook.productions import Production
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


def test_venue_bookings_and_blackouts(db: sqlite3.Connection, production: Production) -> None:
    venue = make_venue(db)
    booking = act(
        book_venue,
        db,
        venue.id,
        booking_on="2027-03-01",
        starts_at="18:00",
        ends_at="22:00",
        production_id=production.id,
        purpose="performance",
    )
    assert get_booking(db, booking.id).status == "confirmed"
    assert list_bookings(db, venue.id, status="confirmed").total == 1
    with raises_code("venue_booking_overlap"):
        act(
            book_venue,
            db,
            venue.id,
            booking_on="2027-03-01",
            starts_at="21:00",
            ends_at="23:00",
        )
    tentative = act(
        book_venue,
        db,
        venue.id,
        booking_on="2027-03-01",
        starts_at="21:00",
        ends_at="23:00",
        status="tentative",
    )
    with raises_code("venue_booking_overlap"):
        act(set_booking_status, db, tentative.id, status="confirmed")
    act(set_booking_status, db, booking.id, status="cancelled")
    act(set_booking_status, db, tentative.id, status="confirmed")
    with raises_code("venue_booking_transition_invalid"):
        act(set_booking_status, db, booking.id, status="confirmed")
    with raises_code("venue_booking_times_inverted"):
        act(
            book_venue,
            db,
            venue.id,
            booking_on="2027-03-02",
            starts_at="22:00",
            ends_at="18:00",
        )
    act(
        add_blackout,
        db,
        venue.id,
        starts_on="2027-04-01",
        ends_on="2027-04-10",
        reason="refurbishment",
    )
    assert list_blackouts(db, venue.id).total == 1
    with raises_code("venue_blackout"):
        act(
            book_venue,
            db,
            venue.id,
            booking_on="2027-04-05",
            starts_at="18:00",
            ends_at="22:00",
        )
    between = bookings_between(db, since="2027-03-01", until="2027-03-31")
    assert between[0]["venue_code"] == "VEN-GRAND"
    usage = venue_utilisation(db, since="2027-03-01", until="2027-03-31")
    assert usage[0]["confirmed"] == 1
