"""Rigging systems and inspections."""

from __future__ import annotations

import sqlite3

from conftest import CliRunner, act, raises_code
from promptbook.analytics_season import rigging_due_by_venue
from promptbook.rigging import (
    RiggingSystem,
    complete_inspection,
    get_system,
    inspections_by_result,
    install_system,
    list_inspections,
    list_systems,
    schedule_inspection,
    set_inspection_status,
    set_system_status,
    systems_by_status,
    update_inspection,
    update_system,
)


def _fly_bar(conn: sqlite3.Connection) -> RiggingSystem:
    return act(
        install_system,
        conn,
        code="RIG-FLY-1",
        name="Fly bar one",
        load_capacity_kg=500,
        installed_on="2026-06-01",
        last_inspection_on="2026-12-01",
        next_inspection_on="2027-06-01",
    )


def test_inspection_completion_moves_dates(db: sqlite3.Connection) -> None:
    fly_bar = _fly_bar(db)
    assert fly_bar.status == "in_service"
    assert not fly_bar.inspection_due
    annual = act(
        schedule_inspection,
        db,
        fly_bar.id,
        inspector="Rita Rigger",
        inspected_on="2027-05-20",
        load_tested_kg=450,
        result="passed",
        next_due_on="2027-11-20",
    )
    with raises_code("inspection_complete_via_complete"):
        act(set_inspection_status, db, annual.id, status="completed")
    completed = act(complete_inspection, db, annual.id)
    assert completed.passed
    refreshed = get_system(db, fly_bar.id)
    assert refreshed.last_inspection_on == "2027-05-20"
    assert refreshed.next_inspection_on == "2027-11-20"
    assert list_inspections(db, fly_bar.id, status="completed").total == 1


def test_rigging_guards_and_reports(db: sqlite3.Connection) -> None:
    fly_bar = _fly_bar(db)
    overloaded = act(
        schedule_inspection,
        db,
        fly_bar.id,
        inspector="Rita Rigger",
        inspected_on="2027-05-20",
        load_tested_kg=600,
        result="passed",
        next_due_on="2027-11-20",
    )
    with raises_code("rigging_overload_test"):
        act(complete_inspection, db, overloaded.id)
    act(update_inspection, db, overloaded.id, load_tested_kg=500, result="failed")
    act(complete_inspection, db, overloaded.id)
    assert get_system(db, fly_bar.id).status == "out_of_service"
    assert list_systems(db, status="out_of_service").total == 1
    status_rows = systems_by_status(db)
    assert status_rows[0]["status"] == "out_of_service"
    assert inspections_by_result(db)[0]["result"] == "failed"
    due_rows = rigging_due_by_venue(db, as_of="2027-12-01")
    assert due_rows[0]["overdue"] == 1
    renamed = act(update_system, db, fly_bar.id, name="Fly bar one")
    assert renamed.code == "RIG-FLY-1"
    act(set_system_status, db, fly_bar.id, status="in_service")
    assert get_system(db, fly_bar.id).status == "in_service"


def test_rigging_cli_round_trip(cli: CliRunner) -> None:
    system = cli.ok(
        "rigging-systems",
        "add",
        "--code",
        "RIG-CLI",
        "--name",
        "Cli fly bar",
        "--load-capacity-kg",
        "500",
        "--installed-on",
        "2026-06-01",
        "--next-inspection-on",
        "2027-06-01",
    )
    inspection = cli.ok(
        "rigging-inspections",
        "add",
        "--id",
        str(system["id"]),
        "--inspector",
        "Rita Rigger",
        "--inspected-on",
        "2027-05-20",
        "--load-tested-kg",
        "450",
        "--result",
        "passed",
        "--next-due-on",
        "2027-11-20",
    )
    completed = cli.ok("rigging-inspections", "complete", "--id", str(inspection["id"]))
    assert completed["status"] == "completed"
    shown = cli.ok("rigging-systems", "show", "--id", str(system["id"]))
    assert shown["next_inspection_on"] == "2027-11-20"
    by_status = cli.ok("rigging-systems", "by-status")
    assert by_status["items"][0]["status"] == "in_service"
    by_result = cli.ok("rigging-inspections", "by-result")
    assert by_result["items"][0]["result"] == "passed"
    due = cli.ok("analytics", "rigging-due", "--as-of", "2027-12-01")
    assert due["items"][0]["overdue"] == 1


def test_rigging_safety_refusals(db: sqlite3.Connection) -> None:
    from conftest import refuses

    fly_bar = _fly_bar(db)
    pending = act(
        schedule_inspection, db, fly_bar.id, inspector="Rita Rigger", inspected_on="2027-05-20"
    )
    refuses("inspection_result_required", complete_inspection, db, pending.id)
    refuses(
        "rigging_inspections_scheduled", set_system_status, db, fly_bar.id, status="decommissioned"
    )
    act(update_inspection, db, pending.id, result="passed", load_tested_kg=900)
    refuses("rigging_overload_test", complete_inspection, db, pending.id)
    act(update_inspection, db, pending.id, load_tested_kg=400)
    act(complete_inspection, db, pending.id)
    refuses("inspection_not_scheduled", complete_inspection, db, pending.id)
    act(set_system_status, db, fly_bar.id, status="decommissioned")
    refuses(
        "rigging_decommissioned",
        schedule_inspection,
        db,
        fly_bar.id,
        inspector="Rita Rigger",
        inspected_on="2027-06-01",
    )
