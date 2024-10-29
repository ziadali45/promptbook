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
    production_id, performance_id = make_performance(db)
    overture = act(
        create_work, db, code="MUS-OVERTURE", title="Overture",
        composer="Ada Composer", royalty_bp=300, duration_minutes=6,
    )
    usage = act(
        record_usage, db, overture.id, production_id=production_id,
        performance_id=performance_id, used_on="2027-03-01",
        gross_cents=200000,
    )
    assert usage.royalty_cents == 6000
    assert usage.status == "planned"
    other_show = make_production(db, code="PROD-OTHER", title="Other Show")
    with raises_code("usage_performance_mismatch"):
        act(
            record_usage, db, overture.id, production_id=other_show.id,
            performance_id=performance_id, used_on="2027-03-02",
        )
    assert len(list_usages(db, overture.id).items) == 1


def test_inactive_work_and_zero_royalty_guards(db: sqlite3.Connection) -> None:
    hamlet = make_production(db)
    free_cue = act(
        create_work, db, code="MUS-FREE", title="Free Cue",
        composer="Public Domain", royalty_bp=0,
    )
    usage = act(
        record_usage, db, free_cue.id, production_id=hamlet.id,
        used_on="2027-03-01", gross_cents=50000,
    )
    act(set_usage_status, db, usage.id, status="reported")
    with raises_code("usage_no_royalty"):
        act(set_usage_status, db, usage.id, status="invoiced")
    act(set_work_active, db, free_cue.id, active=False)
    with raises_code("music_work_inactive"):
        act(
            record_usage, db, free_cue.id, production_id=hamlet.id,
            used_on="2027-03-03",
        )
