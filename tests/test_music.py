"""Music works and royalty usages."""

from __future__ import annotations

import sqlite3

from conftest import CliRunner, act, make_performance, make_production, raises_code
from promptbook.music import (
    create_work,
    list_usages,
    record_usage,
    royalties_by_production,
    royalty_for,
    set_usage_status,
    set_work_active,
    unpaid_royalties,
)


def test_royalty_arithmetic_floors_to_cents() -> None:
    assert royalty_for(100000, 250) == 2500
    assert royalty_for(999, 333) == 33
    assert royalty_for(0, 500) == 0


def test_usage_records_computed_royalty(db: sqlite3.Connection) -> None:
    music_production, music_performance = make_performance(db)
    overture = act(
        create_work,
        db,
        code="MUS-OVERTURE",
        title="Overture",
        composer="Ada Composer",
        royalty_bp=300,
        duration_minutes=6,
    )
    usage = act(
        record_usage,
        db,
        overture.id,
        music_production=music_production,
        music_performance=music_performance,
        used_on="2027-03-01",
        gross_cents=200000,
    )
    assert usage.royalty_cents == 6000
    assert usage.status == "planned"
    other_show = make_production(db, code="PROD-OTHER", title="Other Show")
    with raises_code("usage_performance_mismatch"):
        act(
            record_usage,
            db,
            overture.id,
            music_production=other_show.id,
            music_performance=music_performance,
            used_on="2027-03-02",
        )
    assert len(list_usages(db, overture.id).items) == 1


def test_inactive_work_and_zero_royalty_guards(db: sqlite3.Connection) -> None:
    hamlet = make_production(db)
    free_cue = act(
        create_work,
        db,
        code="MUS-FREE",
        title="Free Cue",
        composer="Public Domain",
        royalty_bp=0,
    )
    usage = act(
        record_usage,
        db,
        free_cue.id,
        music_production=hamlet.id,
        used_on="2027-03-01",
        gross_cents=50000,
    )
    act(set_usage_status, db, usage.id, status="reported")
    with raises_code("usage_no_royalty"):
        act(set_usage_status, db, usage.id, status="invoiced")
    act(set_work_active, db, free_cue.id, active=False)
    with raises_code("music_work_inactive"):
        act(
            record_usage,
            db,
            free_cue.id,
            music_production=hamlet.id,
            used_on="2027-03-03",
        )


def test_royalty_reports(db: sqlite3.Connection) -> None:
    hamlet = make_production(db)
    score = act(
        create_work,
        db,
        code="MUS-SCORE",
        title="Incidental Score",
        composer="Nia Notes",
        royalty_bp=500,
    )
    first_use = act(
        record_usage,
        db,
        score.id,
        music_production=hamlet.id,
        used_on="2027-03-01",
        gross_cents=100000,
    )
    act(set_usage_status, db, first_use.id, status="reported")
    totals = royalties_by_production(db)
    assert totals[0]["royalty_cents"] == 5000
    assert totals[0]["paid_cents"] == 0
    waiting = unpaid_royalties(db, as_of="2027-03-11")
    assert waiting[0]["composer"] == "Nia Notes"
    assert waiting[0]["days_waiting"] == 10
    act(set_usage_status, db, first_use.id, status="invoiced")
    act(set_usage_status, db, first_use.id, status="paid")
    assert unpaid_royalties(db, as_of="2027-03-11") == []
    assert royalties_by_production(db)[0]["paid_cents"] == 5000


def test_music_cli_round_trip(cli: CliRunner) -> None:
    show = cli.ok("productions", "add", "--code", "PROD-MUS", "--title", "Music Show")
    work = cli.ok(
        "music-works",
        "add",
        "--code",
        "MUS-CLI",
        "--title",
        "Cli Score",
        "--composer",
        "Cli Composer",
        "--royalty-bp",
        "400",
    )
    usage = cli.ok(
        "music-usages",
        "add",
        "--id",
        str(work["id"]),
        "--production-id",
        str(show["id"]),
        "--used-on",
        "2027-03-01",
        "--gross-cents",
        "1000.00",
    )
    assert usage["royalty_cents"] == 4000
    royalties = cli.ok("music-works", "royalties")
    assert royalties["items"][0]["production_code"] == "PROD-MUS"
    cli.ok("music-usages", "status", "--id", str(usage["id"]), "--status", "reported")
    unpaid = cli.ok("music-usages", "unpaid", "--as-of", "2027-03-05")
    assert unpaid["items"][0]["work_code"] == "MUS-CLI"
