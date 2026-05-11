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
    _seating_production, seating_performance = make_performance(conn, capacity=40)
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
    return stalls.id, seating_performance


def test_holds_cannot_pass_section_capacity(db: sqlite3.Connection) -> None:
    stalls_id, seating_performance = _stalls(db)
    school_hold = act(
        place_hold,
        db,
        stalls_id,
        seating_performance=seating_performance,
        holder="School Group",
        seats=7,
        held_on="2027-02-01",
    )
    assert school_hold.status == "held"
    with raises_code("section_overheld"):
        act(
            place_hold,
            db,
            stalls_id,
            seating_performance=seating_performance,
            holder="Late Group",
            seats=4,
            held_on="2027-02-02",
        )
    act(set_hold_status, db, school_hold.id, status="released")
    late_hold = act(
        place_hold,
        db,
        stalls_id,
        seating_performance=seating_performance,
        holder="Late Group",
        seats=4,
        held_on="2027-02-02",
    )
    assert late_hold.seats == 4
    with raises_code("section_overheld"):
        act(set_hold_status, db, school_hold.id, status="held")
    assert len(list_holds(db, stalls_id).items) == 2


def test_hold_venue_mismatch_refused(db: sqlite3.Connection) -> None:
    _stalls_id, seating_performance = _stalls(db)
    other_venue = act(create_venue, db, code="VEN-OTHER", name="Other Hall", capacity=80)
    balcony = act(
        create_section,
        db,
        venue_id=other_venue.id,
        code="SEC-BALCONY",
        name="Balcony",
        capacity=20,
    )
    with raises_code("hold_venue_mismatch"):
        act(
            place_hold,
            db,
            balcony.id,
            seating_performance=seating_performance,
            holder="Wrong Hall",
            seats=2,
            held_on="2027-02-01",
        )
    with raises_code("hold_window_invalid"):
        act(
            place_hold,
            db,
            _stalls_id,
            seating_performance=seating_performance,
            holder="Backwards",
            seats=1,
            held_on="2027-02-10",
            expires_on="2027-02-01",
        )


def test_availability_and_expiry_reports(db: sqlite3.Connection) -> None:
    stalls_id, seating_performance = _stalls(db)
    act(
        place_hold,
        db,
        stalls_id,
        seating_performance=seating_performance,
        holder="Press Row",
        seats=3,
        held_on="2027-02-01",
        expires_on="2027-02-05",
    )
    availability = section_availability(db, seating_performance)
    assert availability[0]["reserved"] == 3
    assert availability[0]["free"] == 7
    expiring = holds_expiring(db, as_of="2027-02-07")
    assert expiring[0]["holder"] == "Press Row"
    assert expiring[0]["days_past_expiry"] == 2
    assert holds_expiring(db, as_of="2027-02-04") == []


def test_seat_cli_round_trip(cli: CliRunner) -> None:
    hall = cli.ok("venues", "add", "--code", "VEN-SEAT", "--name", "Seat Hall", "--capacity", "50")
    show = cli.ok("productions", "add", "--code", "PROD-SEAT", "--title", "Seat Show")
    night = cli.ok(
        "performances",
        "schedule",
        "--id",
        str(show["id"]),
        "--venue-id",
        str(hall["id"]),
        "--performance-on",
        "2027-03-01",
        "--starts-at",
        "19:30",
    )
    stalls = cli.ok(
        "seat-sections",
        "add",
        "--code",
        "SEC-CLI",
        "--name",
        "Stalls",
        "--venue-id",
        str(hall["id"]),
        "--capacity",
        "6",
    )
    held = cli.ok(
        "seat-holds",
        "add",
        "--id",
        str(stalls["id"]),
        "--performance-id",
        str(night["id"]),
        "--holder",
        "Cli Group",
        "--seats",
        "4",
        "--held-on",
        "2027-02-01",
    )
    assert held["status"] == "held"
    availability = cli.ok("seat-sections", "availability", "--id", str(night["id"]))
    assert availability["items"][0]["free"] == 2
    refused = cli.fails(
        1,
        "seat-holds",
        "add",
        "--id",
        str(stalls["id"]),
        "--performance-id",
        str(night["id"]),
        "--holder",
        "Too Many",
        "--seats",
        "3",
        "--held-on",
        "2027-02-02",
    )
    assert refused["error"] == "section_overheld"
