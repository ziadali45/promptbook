"""House reports: filing guards and curtain delays."""

from __future__ import annotations

import sqlite3

from conftest import CliRunner, act, make_performance, refuses
from promptbook.house_reports import (
    curtain_delay_summary,
    file_house_report,
    list_house_reports,
)


def test_file_house_report(db: sqlite3.Connection) -> None:
    house_production, house_performance = make_performance(db)
    report = act(
        file_house_report,
        db,
        house_performance,
        house_count=8,
        reported_on="2027-03-01",
        curtain_delay_minutes=5,
        incidents="Latecomers held",
    )
    assert report.status == "filed"
    assert report.reported_by == "sam"
    assert list_house_reports(db, house_performance).total == 1
    summary = curtain_delay_summary(db, house_production)
    assert summary["reports"] == 1
    assert summary["late_curtains"] == 1
    assert summary["worst_delay_minutes"] == 5
    assert summary["total_house"] == 8


def test_house_report_guards(db: sqlite3.Connection) -> None:
    _house_production, house_performance = make_performance(db)
    refuses(
        "house_count_negative",
        file_house_report,
        db,
        house_performance,
        house_count=-1,
        reported_on="2027-03-01",
    )
    refuses(
        "curtain_delay_negative",
        file_house_report,
        db,
        house_performance,
        house_count=5,
        reported_on="2027-03-01",
        curtain_delay_minutes=-2,
    )
    refuses(
        "house_over_capacity",
        file_house_report,
        db,
        house_performance,
        house_count=999,
        reported_on="2027-03-01",
    )
    act(file_house_report, db, house_performance, house_count=5, reported_on="2027-03-01")
    refuses(
        "house_report_exists",
        file_house_report,
        db,
        house_performance,
        house_count=5,
        reported_on="2027-03-02",
    )


def test_house_report_cli(cli: CliRunner) -> None:
    cli.ok("init")
    created = cli.ok(
        "productions",
        "add",
        "--code",
        "PROD-H",
        "--title",
        "H",
        "--opens-on",
        "2027-03-01",
        "--closes-on",
        "2027-03-20",
    )
    delays = cli.ok("productions", "curtain-delays", "--id", str(created["id"]))
    assert delays["reports"] == 0


def test_amend_house_report(db: sqlite3.Connection) -> None:
    from promptbook.house_reports import amend_house_report

    _house_production, house_performance = make_performance(db)
    filed = act(
        file_house_report,
        db,
        house_performance,
        house_count=5,
        reported_on="2027-03-01",
        curtain_delay_minutes=2,
    )
    amended = act(
        amend_house_report, db, filed.id, house_count=7, incidents="Recounted at interval"
    )
    assert amended.status == "amended"
    assert amended.house_count == 7
    assert amended.curtain_delay_minutes == 2
    refuses("house_over_capacity", amend_house_report, db, filed.id, house_count=999)
    refuses("curtain_delay_negative", amend_house_report, db, filed.id, curtain_delay_minutes=-1)


def test_missing_house_reports(db: sqlite3.Connection) -> None:
    from promptbook.house_reports import missing_house_reports

    _house_production, house_performance = make_performance(db)
    gaps = missing_house_reports(db, as_of="2027-03-02")
    assert [row["performance_id"] for row in gaps] == [house_performance]
    assert gaps[0]["production_code"] == "PROD-HAMLET"
    act(file_house_report, db, house_performance, house_count=6, reported_on="2027-03-01")
    assert missing_house_reports(db, as_of="2027-03-02") == []


def test_house_fill_by_venue(db: sqlite3.Connection) -> None:
    from promptbook.house_reports import house_fill_by_venue

    _house_production, house_performance = make_performance(db)
    act(file_house_report, db, house_performance, house_count=5, reported_on="2027-03-01")
    rows = house_fill_by_venue(db)
    assert rows[0]["reports"] == 1
    assert rows[0]["house_total"] == 5
    assert rows[0]["fill_bp"] == 5000
