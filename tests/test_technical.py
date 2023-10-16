"""Technical: cues, equipment safety, stock, risk."""

from __future__ import annotations

import sqlite3

from conftest import CliRunner, act, make_performance, make_production, raises_code
from promptbook.technical import (
    adjust_stock,
    create_consumable,
    create_cue,
    create_equipment,
    create_risk_assessment,
    create_set_piece,
    create_show_report,
    cue_sheet,
    get_equipment,
    high_risks,
    low_stock,
    overdue_checks,
    record_safety_check,
    set_risk_assessment_status,
)


def test_cues_unique_per_kind(db: sqlite3.Connection) -> None:
    production = make_production(db)
    act(create_cue, db, production.id, kind="LX", number="12")
    act(create_cue, db, production.id, kind="SQ", number="12")
    with raises_code("cue_exists"):
        act(create_cue, db, production.id, kind="LX", number="12")
    sheet = cue_sheet(db, production.id)
    assert [row["kind"] for row in sheet] == ["LX", "SQ"]
    piece = act(
        create_set_piece, db, production.id, code="SET-WALL", name="Wall"
    )
    assert piece.status == "planned"
    _production_id, performance_id = make_performance(db)
    with raises_code("house_over_capacity"):
        act(
            create_show_report,
            db,
            performance_id,
            reported_by="Sam",
            house_count=11,
        )


def test_safety_failure_and_overdue(db: sqlite3.Connection) -> None:
    item = act(
        create_equipment, db, code="EQ-LX1", name="Lantern", category="lighting"
    )
    act(
        record_safety_check,
        db,
        item.id,
        checked_on="2027-01-01",
        next_due_on="2027-07-01",
        result="fail",
    )
    assert get_equipment(db, item.id).condition == "out_of_service"
    overdue = overdue_checks(db, as_of="2027-07-11")
    assert overdue[0]["days_overdue"] == 10
    act(
        record_safety_check,
        db,
        item.id,
        checked_on="2027-07-12",
        next_due_on="2028-01-12",
        result="pass",
    )
    assert get_equipment(db, item.id).condition == "good"
    assert overdue_checks(db, as_of="2027-07-13") == []
