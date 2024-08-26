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


def test_return_odometer_and_reports(db: sqlite3.Connection) -> None:
    minibus = act(
        create_vehicle,
        db,
        code="BUS-1",
        label="Company minibus",
        kind="minibus",
        seats=16,
        insured_until="2027-06-01",
    )
    trip = act(
        book_vehicle,
        db,
        minibus.id,
        starts_on="2027-05-01",
        ends_on="2027-05-02",
        driver="Jo",
        odometer_start=10000,
    )
    act(set_booking_status, db, trip.id, status="out")
    out_rows = bookings_out(db, as_of="2027-05-04")
    assert out_rows[0]["days_overdue"] == 2
    with raises_code("vehicle_odometer_backwards"):
        act(
            set_booking_status,
            db,
            trip.id,
            status="returned",
            odometer_end=9900,
        )
    done = act(set_booking_status, db, trip.id, status="returned", odometer_end=10420)
    assert done.odometer_end == 10420
    usage = vehicle_utilisation(db, since="2027-05-01", until="2027-05-31")
    assert usage[0]["booked_days"] == 2
    assert usage[0]["distance_km"] == 420
    expiring = cover_expiring(db, as_of="2027-05-15")
    assert expiring[0]["code"] == "BUS-1"
    assert expiring[0]["days_left"] == 17
