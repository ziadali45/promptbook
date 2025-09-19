"""Core production depth: lifecycle windows and gates."""

from __future__ import annotations

import sqlite3

from conftest import make_production
from promptbook.productions import run_window


def test_run_window_counts_inclusive_run_days(db: sqlite3.Connection) -> None:
    show = make_production(db)
    window = run_window(db, show.id, as_of="2027-02-15")
    assert window["days_to_opening"] == 14
    assert window["run_days"] == 20
    assert window["has_opened"] is False
    later = run_window(db, show.id, as_of="2027-03-21")
    assert later["has_opened"] is True
    assert later["has_closed"] is True
    assert later["days_to_opening"] == -20


def test_clone_production_starts_fresh(db: sqlite3.Connection) -> None:
    from conftest import act
    from promptbook.productions import clone_production, set_production_status

    show = make_production(db)
    act(set_production_status, db, show.id, status="casting")
    revival = act(
        clone_production,
        db,
        show.id,
        code="PROD-HAMLET-28",
        opens_on="2028-03-01",
        closes_on="2028-03-20",
    )
    assert revival.title == "Hamlet"
    assert revival.status == "planned"
    assert revival.opens_on == "2028-03-01"


def test_closing_soon(db: sqlite3.Connection) -> None:
    from conftest import act
    from promptbook.productions import closing_soon, set_production_status

    show = make_production(db)
    for status in ("casting", "rehearsing", "tech", "running"):
        act(set_production_status, db, show.id, status=status)
    soon = closing_soon(db, as_of="2027-03-10", within_days=14)
    assert [row["code"] for row in soon] == ["PROD-HAMLET"]
    assert soon[0]["days_left"] == 10
    assert closing_soon(db, as_of="2027-03-01", within_days=7) == []


def test_production_timeline(db: sqlite3.Connection) -> None:
    from conftest import act
    from promptbook.productions import production_timeline
    from promptbook.rehearsals import schedule_rehearsal

    show = make_production(db)
    act(
        schedule_rehearsal,
        db,
        show.id,
        rehearsal_on="2027-02-10",
        starts_at="10:00",
        ends_at="13:00",
        called_by="director",
        focus="Act one",
    )
    timeline = production_timeline(db, show.id)
    assert timeline[0]["kind"] == "rehearsal"
    assert timeline[0]["label"] == "Act one"
    assert timeline[0]["on_date"] == "2027-02-10"


def test_playwright_summary(db: sqlite3.Connection) -> None:
    from promptbook.productions import playwright_summary

    make_production(db)
    make_production(db, code="PROD-OTHELLO", title="Othello")
    summary = playwright_summary(db)
    assert summary[0]["playwright"] == "William Shakespeare"
    assert summary[0]["productions"] == 2


def test_overlapping_productions(db: sqlite3.Connection) -> None:
    from promptbook.productions import overlapping_productions

    make_production(db)
    make_production(
        db, code="PROD-OTHELLO", title="Othello", opens_on="2027-03-10", closes_on="2027-04-01"
    )
    pairs = overlapping_productions(db)
    assert len(pairs) == 1
    assert pairs[0]["second_code"] == "PROD-OTHELLO"


def test_close_blockers(db: sqlite3.Connection) -> None:
    from promptbook.productions import close_blockers

    show = make_production(db)
    result = close_blockers(db, show.id, as_of="2027-03-21")
    assert result["can_close"] is True
    assert result["future_performances"] == 0


def test_revival_candidates(db: sqlite3.Connection) -> None:
    from conftest import act
    from promptbook.productions import revival_candidates, set_production_status

    show = make_production(db)
    act(set_production_status, db, show.id, status="closed")
    candidates = revival_candidates(db)
    assert [row["code"] for row in candidates] == ["PROD-HAMLET"]


def test_openings_by_week(db: sqlite3.Connection) -> None:
    from promptbook.productions import openings_by_week

    hamlet = make_production(db)
    assert hamlet.opens_on == "2027-03-01"
    weeks = openings_by_week(db)
    assert weeks[0]["openings"] == 1
    assert weeks[0]["production_codes"] == "PROD-HAMLET"


def test_season_load(db: sqlite3.Connection) -> None:
    from promptbook.production_reports import season_load

    make_production(db)
    rows = season_load(db, since="2027-01-01", until="2027-12-31")
    assert rows
    assert sum(int(row["openings"]) for row in rows) == 1


def test_company_size_empty(db: sqlite3.Connection) -> None:
    from promptbook.production_reports import company_size

    show = make_production(db)
    size = company_size(db, show.id)
    assert size["roles"] == 0
    assert size["principals"] == 0
    assert size["roles_unconfirmed"] == 0


def test_run_length_distribution(db: sqlite3.Connection) -> None:
    from promptbook.production_reports import run_length_distribution

    make_production(db)
    report = run_length_distribution(db)
    assert report["productions"] == 1
    assert report["buckets"]["2_to_4_weeks"] == 1
    assert report["median_days"] == report["longest_days"]
