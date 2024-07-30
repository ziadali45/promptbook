"""Vehicles and vehicle bookings."""

from __future__ import annotations

import sqlite3

from conftest import act, raises_code
from promptbook.vehicles import (
    book_vehicle,
    bookings_out,
    cover_expiring,
    create_vehicle,
    list_bookings,
    set_booking_status,
    vehicle_utilisation,
)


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


def test_lapsed_cover_refused(db: sqlite3.Connection) -> None:
    truck = act(
        create_vehicle,
        db,
        code="TRUCK-1",
        label="Set truck",
        kind="truck",
        insured_until="2027-05-10",
    )
    with raises_code("vehicle_cover_lapsed"):
        act(
            book_vehicle,
            db,
            truck.id,
            starts_on="2027-05-09",
            ends_on="2027-05-11",
        )
    inside = act(book_vehicle, db, truck.id, starts_on="2027-05-09", ends_on="2027-05-10")
    assert inside.ends_on == "2027-05-10"

