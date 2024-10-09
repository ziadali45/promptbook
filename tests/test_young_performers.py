"""Young performer licences and chaperone shifts."""

from __future__ import annotations

import sqlite3

from conftest import CliRunner, act, make_person, raises_code
from promptbook.young_performers import (
    YoungPerformerLicence,
    apply_licence,
    licence_hours,
    licences_expiring,
    list_shifts,
    roster_shift,
    set_licence_status,
    unchaperoned_shifts,
)


def _granted(conn: sqlite3.Connection, **overrides: object) -> YoungPerformerLicence:
    performer = make_person(conn, code="PER-YOUNG", name="Young Performer")
    values: dict[str, object] = {
        "code": "LIC-YOUNG",
        "person_id": performer.id,
        "guardian": "Pat Guardian",
        "issued_on": "2027-03-01",
        "expires_on": "2027-05-31",
        "max_hours_week": 6,
    }
    values.update(overrides)
    licence = act(apply_licence, conn, **values)
    return act(set_licence_status, conn, licence.id, status="granted")


def test_grant_needs_guardian_and_window(db: sqlite3.Connection) -> None:
    performer = make_person(db, code="PER-KID", name="Kid Actor")
    bare = act(apply_licence, db, code="LIC-BARE", person_id=performer.id)
    with raises_code("licence_incomplete"):
        act(set_licence_status, db, bare.id, status="granted")
    with raises_code("licence_window_invalid"):
        act(
            apply_licence,
            db,
            code="LIC-BACKWARD",
            person_id=performer.id,
            issued_on="2027-05-01",
            expires_on="2027-04-01",
        )
    with raises_code("person_not_found"):
        act(apply_licence, db, code="LIC-GHOST", person_id=999)


def test_shift_inside_licence_terms(db: sqlite3.Connection) -> None:
    licence = _granted(db)
    chaperone = make_person(db, code="PER-CHAP", name="Chris Chaperone")
    evening = act(
        roster_shift,
        db,
        licence.id,
        shift_on="2027-03-05",
        starts_at="18:00",
        ends_at="21:00",
        chaperone_id=chaperone.id,
        venue="Grand",
    )
    assert evening.status == "rostered"
    with raises_code("shift_after_licence"):
        act(
            roster_shift,
            db,
            licence.id,
            shift_on="2027-06-01",
            starts_at="18:00",
            ends_at="20:00",
        )
    with raises_code("chaperone_is_performer"):
        act(
            roster_shift,
            db,
            licence.id,
            shift_on="2027-03-06",
            starts_at="10:00",
            ends_at="12:00",
            chaperone_id=licence.person_id,
        )


def test_weekly_hours_cap_and_overlap(db: sqlite3.Connection) -> None:
    licence = _granted(db)
    act(
        roster_shift,
        db,
        licence.id,
        shift_on="2027-03-01",
        starts_at="09:00",
        ends_at="13:00",
    )
    with raises_code("shift_overlap"):
        act(
            roster_shift,
            db,
            licence.id,
            shift_on="2027-03-01",
            starts_at="12:00",
            ends_at="14:00",
        )
    with raises_code("licence_hours_cap"):
        act(
            roster_shift,
            db,
            licence.id,
            shift_on="2027-03-03",
            starts_at="09:00",
            ends_at="12:00",
        )
    fitted = act(
        roster_shift,
        db,
        licence.id,
        shift_on="2027-03-03",
        starts_at="09:00",
        ends_at="11:00",
    )
    assert fitted.ends_at == "11:00"
    assert len(list_shifts(db, licence.id).items) == 2


def test_licence_reports(db: sqlite3.Connection) -> None:
    licence = _granted(db, expires_on="2027-03-20")
    act(
        roster_shift,
        db,
        licence.id,
        shift_on="2027-03-05",
        starts_at="18:00",
        ends_at="20:30",
        venue="Grand",
    )
    expiring = licences_expiring(db, as_of="2027-03-01")
    assert expiring[0]["performer"] == "Young Performer"
    assert expiring[0]["days_left"] == 19
    gaps = unchaperoned_shifts(db, as_of="2027-03-01")
    assert gaps[0]["venue"] == "Grand"
    hours = licence_hours(db, since="2027-03-01", until="2027-03-31")
    assert hours[0]["minutes"] == 150
    assert hours[0]["shifts"] == 1
    assert unchaperoned_shifts(db, as_of="2027-03-06") == []


def test_licence_cli_round_trip(cli: CliRunner) -> None:
    performer = cli.ok("people", "add", "--code", "PER-YCLI", "--name", "Young Cli")
    licence = cli.ok(
        "young-performer-licences",
        "add",
        "--code",
        "LIC-CLI",
        "--person-id",
        str(performer["id"]),
        "--guardian",
        "Pat Guardian",
        "--issued-on",
        "2027-03-01",
        "--expires-on",
        "2027-05-31",
    )
    granted = cli.ok(
        "young-performer-licences",
        "status",
        "--id",
        str(licence["id"]),
        "--status",
        "granted",
    )
    assert granted["status"] == "granted"
    shift = cli.ok(
        "chaperone-shifts",
        "add",
        "--id",
        str(licence["id"]),
        "--shift-on",
        "2027-03-05",
        "--starts-at",
        "18:00",
        "--ends-at",
        "21:00",
    )
    assert shift["status"] == "rostered"
    gaps = cli.ok("chaperone-shifts", "unchaperoned", "--as-of", "2027-03-01")
    assert gaps["items"][0]["licence_code"] == "LIC-CLI"
