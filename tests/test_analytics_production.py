"""Production analytics reports."""

from __future__ import annotations

import sqlite3

from conftest import make_production, make_role, seed_row
from promptbook.analytics_planning import (
    budget_category_burn,
    rehearsal_focus_mix,
    rights_royalty_exposure,
    scene_running_time,
)
from promptbook.analytics_production import (
    action_item_ageing,
    budget_burn_by_production,
    budget_forecast,
    casting_coverage,
    decision_activity,
    milestone_health,
    readiness_by_production,
    risk_exposure_by_production,
    scene_progress,
)
from promptbook.people import Person


def test_readiness_share_and_blocked(db: sqlite3.Connection) -> None:
    production = make_production(db, code="PROD-READY", title="Readiness")
    for area, status in (("set", "ready"), ("cast", "waived"), ("props", "blocked")):
        seed_row(
            db,
            "readiness_items",
            production_id=production.id,
            area=area,
            item=f"{area} check",
            status=status,
        )
    rows = readiness_by_production(db)
    assert rows[0]["items"] == 3
    assert rows[0]["done_items"] == 2
    assert rows[0]["blocked_items"] == 1
    assert rows[0]["ready_bp"] == 6666


def test_readiness_empty_production(db: sqlite3.Connection) -> None:
    make_production(db, code="PROD-EMPTY", title="Empty")
    rows = readiness_by_production(db)
    assert rows[0]["items"] == 0
    assert rows[0]["ready_bp"] == 0


def test_milestone_health_overdue(db: sqlite3.Connection) -> None:
    production = make_production(db, code="PROD-MILE", title="Milestones")
    for name, due, status in (
        ("cast", "2027-02-01", "reached"),
        ("set", "2027-02-10", "pending"),
        ("tech", "2027-03-01", "missed"),
    ):
        seed_row(
            db,
            "milestones",
            production_id=production.id,
            name=name,
            due_on=due,
            status=status,
        )
    rows = milestone_health(db, as_of="2027-02-15")
    assert rows[0]["overdue"] == 1
    assert rows[0]["reached_bp"] == 3333
    assert rows[0]["missed"] == 1


def test_budget_burn(db: sqlite3.Connection) -> None:
    production = make_production(db, code="PROD-BURN", title="Budget Burn")
    seed_row(
        db,
        "budget_lines",
        production_id=production.id,
        category="set",
        planned_cents=10000,
        committed_cents=6000,
        actual_cents=4500,
        status="approved",
    )
    rows = budget_burn_by_production(db)
    assert rows[0]["burn_bp"] == 4500
    assert rows[0]["remaining_cents"] == 5500


def test_risk_exposure(db: sqlite3.Connection) -> None:
    production = make_production(db, code="PROD-RISK", title="Risk Exposure")
    seed_row(
        db,
        "risks",
        production_id=production.id,
        title="Rain",
        likelihood=4,
        impact=5,
        status="open",
    )
    seed_row(
        db,
        "risks",
        production_id=production.id,
        title="Old",
        likelihood=5,
        impact=5,
        status="closed",
    )
    rows = risk_exposure_by_production(db)
    assert rows[0]["open_risks"] == 1
    assert rows[0]["exposure"] == 20
    assert rows[0]["unowned"] == 1


def test_scene_progress(db: sqlite3.Connection) -> None:
    production = make_production(db, code="PROD-SCENE", title="Scene Progress")
    for number, status, minutes in ((1, "staged", 20), (2, "planned", 15), (3, "cut", 5)):
        seed_row(
            db,
            "scenes",
            production_id=production.id,
            act_number=1,
            scene_number=number,
            status=status,
            estimated_minutes=minutes,
        )
    progress = scene_progress(db)
    assert progress[0]["staged_bp"] == 5000
    assert progress[0]["estimated_minutes"] == 40


def test_action_item_ageing(db: sqlite3.Connection) -> None:
    production = make_production(db, code="PROD-ACTION", title="Action Ageing")
    seed_row(
        db,
        "action_items",
        production_id=production.id,
        title="Fix flat",
        priority="high",
        status="open",
        due_on="2027-01-15",
    )
    ageing = action_item_ageing(db, as_of="2027-03-01")
    assert ageing[0]["overdue"] == 1
    assert ageing[0]["stale"] == 1
    assert ageing[0]["unowned"] == 1


def test_casting_coverage(db: sqlite3.Connection, person: Person) -> None:
    production = make_production(db, code="PROD-COVER", title="Casting Cover")
    role = make_role(db, production.id)
    make_role(db, production.id, code="ROLE-OPHELIA", name="Ophelia", kind="supporting")
    seed_row(db, "castings", role_id=role.id, person_id=person.id, status="accepted")
    coverage = casting_coverage(db)
    assert coverage[0]["roles"] == 2
    assert coverage[0]["cast_bp"] == 5000
    assert coverage[0]["uncast_roles"] == 1


def test_decision_activity(db: sqlite3.Connection) -> None:
    production = make_production(db, code="PROD-DECIDE", title="Decisions")
    seed_row(
        db,
        "decisions",
        production_id=production.id,
        decided_on="2027-03-05",
        decision="Extend run",
        decided_by="sam",
        rationale="Sold out",
    )
    decisions = decision_activity(db, since="2027-03-01", until="2027-03-31")
    assert decisions[0]["decisions"] == 1
    assert decisions[0]["rationale_bp"] == 10000


def test_budget_forecast(db: sqlite3.Connection) -> None:
    production = make_production(db, code="PROD-FORECAST", title="Forecast")
    seed_row(
        db,
        "budget_lines",
        production_id=production.id,
        category="set",
        planned_cents=10000,
        committed_cents=8000,
        actual_cents=3000,
        status="approved",
    )
    forecast = budget_forecast(db, production.id, as_of="2027-03-01")
    assert forecast["forecast_cents"] == 8000
    assert forecast["variance_cents"] == 2000
    assert forecast["forecast_bp"] == 8000


def test_rights_royalty_exposure_flags_soon(db: sqlite3.Connection) -> None:
    hamlet = make_production(db, code="PROD-RIGHTS", title="Rights Show")
    seed_row(
        db,
        "rights_licences",
        production_id=hamlet.id,
        rights_holder="Estate",
        territory="UK",
        starts_on="2027-01-01",
        ends_on="2027-04-15",
        royalty_bp=800,
        advance_cents=50000,
        status="active",
    )
    licences = rights_royalty_exposure(db, as_of="2027-03-01")
    assert licences[0]["days_remaining"] == 45
    assert licences[0]["expiring_soon"] is True
    assert licences[0]["royalty_bp"] == 800


def test_rehearsal_focus_mix(db: sqlite3.Connection) -> None:
    drama = make_production(db, code="PROD-FOCUS", title="Focus Show")
    for day, focus in (
        ("2027-03-02", "blocking"),
        ("2027-03-03", "blocking"),
        ("2027-03-04", "blocking"),
        ("2027-03-05", "music"),
    ):
        seed_row(
            db,
            "rehearsals",
            production_id=drama.id,
            rehearsal_on=day,
            starts_at="10:00",
            ends_at="13:00",
            called_by="sam",
            focus=focus,
        )
    focuses = rehearsal_focus_mix(db, since="2027-03-01", until="2027-03-31")
    assert focuses[0]["focus"] == "blocking"
    assert focuses[0]["share_bp"] == 7500


def test_budget_category_burn_flags_overspend(db: sqlite3.Connection) -> None:
    musical = make_production(db, code="PROD-MUS", title="Musical")
    seed_row(
        db,
        "budget_lines",
        production_id=musical.id,
        category="set",
        planned_cents=100000,
        committed_cents=90000,
        actual_cents=125000,
        status="approved",
    )
    categories = budget_category_burn(db)
    assert categories[0]["burn_bp"] == 12500
    assert categories[0]["overspent"] is True


def test_scene_running_time(db: sqlite3.Connection) -> None:
    tragedy = make_production(db, code="PROD-TRAG", title="Tragedy")
    for number, minutes, status in (
        (1, 30, "staged"),
        (2, 25, "staged"),
        (3, 20, "staged"),
        (4, 10, "cut"),
    ):
        seed_row(
            db,
            "scenes",
            production_id=tragedy.id,
            act_number=1,
            scene_number=number,
            title=f"Scene {number}",
            estimated_minutes=minutes,
            status=status,
        )
    timings = scene_running_time(db)
    assert timings[0]["estimated_minutes"] == 85
    assert timings[0]["staged_bp"] == 7500
