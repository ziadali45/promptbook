"""Volunteers and shifts."""

from __future__ import annotations

import sqlite3

from conftest import CliRunner, act, make_production, raises_code
from promptbook.analytics_archive import volunteer_hours_by_production
from promptbook.volunteers import (
    Volunteer,
    get_volunteer,
    list_shifts,
    list_volunteers,
    register_volunteer,
    schedule_shift,
    set_shift_status,
    set_volunteer_status,
    shift_minutes_by_role,
    update_shift,
    update_volunteer,
    volunteers_by_status,
)


def _usher(conn: sqlite3.Connection) -> Volunteer:
    volunteer = act(
        register_volunteer,
        conn,
        code="VOL-USHER",
        name="Uma Usher",
        email="uma@example.org",
        skills="front of house",
        joined_on="2027-01-10",
    )
    return act(set_volunteer_status, conn, volunteer.id, status="active")


def test_volunteer_shift_flow(db: sqlite3.Connection) -> None:
    usher = _usher(db)
    assert usher.schedulable
    hamlet = make_production(db)
    shift = act(
        schedule_shift,
        db,
        usher.id,
        production_id=hamlet.id,
        shift_on="2027-03-01",
        role="usher",
        minutes=180,
    )
    assert shift.hours == 3.0
    worked = act(set_shift_status, db, shift.id, status="worked")
    assert worked.status == "worked"
    assert list_shifts(db, usher.id, status="worked").total == 1
    assert list_volunteers(db, status="active").total == 1
    assert get_volunteer(db, usher.id).code == "VOL-USHER"


def test_volunteer_guards_and_reports(db: sqlite3.Connection) -> None:
    applicant = act(register_volunteer, db, code="VOL-NEW", name="Nia New", joined_on="2027-01-11")
    with raises_code("volunteer_not_active"):
        act(schedule_shift, db, applicant.id, shift_on="2027-03-01", role="usher")
    usher = _usher(db)
    hamlet = make_production(db)
    shift = act(
        schedule_shift,
        db,
        usher.id,
        production_id=hamlet.id,
        shift_on="2027-03-01",
        role="usher",
    )
    with raises_code("volunteer_shift_minutes_required"):
        act(set_shift_status, db, shift.id, status="worked")
    with raises_code("volunteer_shifts_scheduled"):
        act(set_volunteer_status, db, usher.id, status="inactive")
    act(update_shift, db, shift.id, minutes=240)
    act(set_shift_status, db, shift.id, status="worked")
    assert volunteers_by_status(db)[0]["volunteers"] >= 1
    assert shift_minutes_by_role(db)[0]["worked_minutes"] == 240
    hours = volunteer_hours_by_production(db)
    assert hours[0]["worked_minutes"] == 240
    renamed = act(update_volunteer, db, usher.id, name="Uma Usher")
    assert renamed.code == "VOL-USHER"


def test_volunteer_cli_round_trip(cli: CliRunner) -> None:
    volunteer = cli.ok(
        "volunteers",
        "add",
        "--code",
        "VOL-CLI",
        "--name",
        "Cli Volunteer",
        "--skills",
        "ushering",
        "--joined-on",
        "2027-01-10",
    )
    cli.ok("volunteers", "status", "--id", str(volunteer["id"]), "--status", "active")
    shift = cli.ok(
        "volunteer-shifts",
        "add",
        "--id",
        str(volunteer["id"]),
        "--shift-on",
        "2027-03-01",
        "--role",
        "usher",
        "--minutes",
        "180",
    )
    worked = cli.ok("volunteer-shifts", "status", "--id", str(shift["id"]), "--status", "worked")
    assert worked["status"] == "worked"
    by_status = cli.ok("volunteers", "by-status")
    assert by_status["items"][0]["status"] == "active"
    by_role = cli.ok("volunteer-shifts", "by-role")
    assert by_role["items"][0]["worked_minutes"] == 180
    hours = cli.ok("analytics", "volunteer-hours")
    assert hours["items"][0]["worked_minutes"] == 180
