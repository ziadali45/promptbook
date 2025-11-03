"""Technical analytics reports."""

from __future__ import annotations

import sqlite3

from conftest import make_performance, seed_row
from promptbook.analytics_technical import (
    consumable_reorder_urgency,
    consumable_stock_health,
    cue_readiness,
    equipment_by_condition,
    equipment_location_load,
    house_counts_by_production,
    incident_rate,
    risk_assessment_exposure,
    safety_check_pass_rate,
    safety_due_by_category,
    set_piece_progress,
)
from promptbook.productions import Production


def test_cue_readiness_by_kind(db: sqlite3.Connection, production: Production) -> None:
    for number, status in (("LX1", "checked"), ("LX2", "checked"), ("LX3", "draft")):
        seed_row(
            db,
            "cues",
            production_id=production.id,
            kind="lighting",
            number=number,
            status=status,
        )
    seed_row(db, "cues", production_id=production.id, kind="sound", number="SQ1", status="plotted")
    rows = cue_readiness(db)
    lighting = next(row for row in rows if row["kind"] == "lighting")
    assert lighting["cues"] == 3
    assert lighting["ready_bp"] == 6666
    assert lighting["draft_cues"] == 1


def test_equipment_by_condition(db: sqlite3.Connection) -> None:
    for code, condition in (("EQ-1", "good"), ("EQ-2", "damaged"), ("EQ-3", "good")):
        seed_row(db, "equipment", code=code, name=code, category="lighting", condition=condition)
    rows = equipment_by_condition(db)
    good = next(row for row in rows if row["condition"] == "good")
    assert good["items"] == 2
    assert good["item_share_bp"] == 6666
    damaged = next(row for row in rows if row["condition"] == "damaged")
    assert damaged["unavailable"] == 1


def test_safety_due_by_category(db: sqlite3.Connection) -> None:
    lamp = seed_row(db, "equipment", code="EQ-LX", name="Lamp", category="lighting")
    seed_row(db, "equipment", code="EQ-SP", name="Speaker", category="sound")
    seed_row(
        db,
        "safety_checks",
        equipment_id=lamp,
        checked_on="2027-01-01",
        result="pass",
        next_due_on="2027-02-01",
    )
    rows = safety_due_by_category(db, as_of="2027-03-01")
    lighting = next(row for row in rows if row["category"] == "lighting")
    assert lighting["overdue"] == 1
    assert lighting["overdue_bp"] == 10000
    sound = next(row for row in rows if row["category"] == "sound")
    assert sound["never_checked"] == 1


def test_house_counts(db: sqlite3.Connection) -> None:
    _production, perf = make_performance(db, capacity=10)
    seed_row(
        db,
        "show_reports",
        performance_id=perf,
        reported_by="Sam",
        house_count=8,
        status="filed",
    )
    rows = house_counts_by_production(db, since="2027-03-01", until="2027-03-31")
    assert rows[0]["house_total"] == 8
    assert rows[0]["house_bp"] == 8000
    assert rows[0]["fullest_house"] == 8


def test_set_piece_progress(db: sqlite3.Connection, production: Production) -> None:
    for code, status in (("SET-1", "ready"), ("SET-2", "building")):
        seed_row(db, "set_pieces", production_id=production.id, code=code, name=code, status=status)
    progress = set_piece_progress(db)
    assert progress[0]["usable_bp"] == 5000
    assert progress[0]["building"] == 1


def test_consumable_stock_health(db: sqlite3.Connection) -> None:
    seed_row(db, "consumables", code="CONS-TAPE", name="Tape", stock=2, reorder_level=5)
    seed_row(db, "consumables", code="CONS-GEL", name="Gel", stock=9, reorder_level=3)
    stock = consumable_stock_health(db)
    assert stock[0]["code"] == "CONS-TAPE"
    assert stock[0]["needs_reorder"] is True
    assert stock[0]["cover_bp"] == 4000


def test_incident_rate(db: sqlite3.Connection) -> None:
    for status in ("open", "closed"):
        seed_row(
            db,
            "house_incidents",
            reported_on="2027-03-05",
            kind="medical",
            severity="minor",
            description=status,
            status=status,
        )
    incidents = incident_rate(db, since="2027-03-01", until="2027-03-31")
    assert incidents[0]["incidents"] == 2
    assert incidents[0]["open_incidents"] == 1
    assert incidents[0]["incident_share_bp"] == 10000


def test_risk_assessment_exposure(db: sqlite3.Connection) -> None:
    seed_row(
        db,
        "risk_assessments",
        activity="rigging",
        hazard="fall",
        likelihood=3,
        impact=4,
        controls="",
        status="approved",
        assessed_on="2027-02-01",
    )
    exposure = risk_assessment_exposure(db)
    assert exposure[0]["scope"] == "company-wide"
    assert exposure[0]["exposure"] == 12
    assert exposure[0]["without_controls"] == 1


def test_safety_check_pass_rate(db: sqlite3.Connection) -> None:
    rig = seed_row(db, "equipment", code="EQ-RIG", name="Rig", category="rigging", condition="good")
    for result in ("pass", "pass", "pass", "fail"):
        seed_row(
            db,
            "safety_checks",
            equipment_id=rig,
            checked_on="2027-02-10",
            result=result,
            next_due_on="2027-08-10",
        )
    outcomes = safety_check_pass_rate(db, since="2027-02-01", until="2027-02-28")
    assert outcomes[0]["checks"] == 4
    assert outcomes[0]["fails"] == 1
    assert outcomes[0]["pass_bp"] == 7500


def test_consumable_reorder_urgency(db: sqlite3.Connection) -> None:
    seed_row(db, "consumables", code="CON-TAPE", name="Tape", stock=0, reorder_level=6)
    seed_row(db, "consumables", code="CON-GEL", name="Gel", stock=3, reorder_level=4)
    seed_row(db, "consumables", code="CON-ROPE", name="Rope", stock=20, reorder_level=5)
    shortages = consumable_reorder_urgency(db)
    assert [item["code"] for item in shortages] == ["CON-TAPE", "CON-GEL"]
    assert shortages[0]["empty"] is True
    assert shortages[1]["stock_bp"] == 7500


def test_equipment_location_load(db: sqlite3.Connection) -> None:
    for code, condition in (
        ("EQ-1", "good"),
        ("EQ-2", "good"),
        ("EQ-3", "good"),
        ("EQ-4", "faulty"),
    ):
        seed_row(
            db,
            "equipment",
            code=code,
            name=code,
            category="lighting",
            condition=condition,
            location="LX store",
        )
    locations = equipment_location_load(db)
    assert locations[0]["items"] == 4
    assert locations[0]["attention_bp"] == 2500
