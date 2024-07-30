"""Vehicles and vehicle bookings."""

from __future__ import annotations

import sqlite3

from conftest import act, raises_code
from promptbook.vehicles import book_vehicle, create_vehicle, list_bookings


def test_booking_overlap_refused(db: sqlite3.Connection) -> None:
    van = act(create_vehicle, db, code="VAN-1", label="Props van", seats=3)
    act(
        book_vehicle,
        db,
        van.id,
        starts_on="2027-05-01",
        ends_on="2027-05-03",
        driver="Sam",
    )
    with raises_code("vehicle_double_booked"):
        act(
            book_vehicle,
            db,
            van.id,
            starts_on="2027-05-03",
            ends_on="2027-05-05",
        )
    later = act(book_vehicle, db, van.id, starts_on="2027-05-04", ends_on="2027-05-04")
    assert later.status == "booked"
    assert len(list_bookings(db, van.id).items) == 2

