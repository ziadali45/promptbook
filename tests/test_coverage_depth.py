"""Refusal branches in depth families."""

from __future__ import annotations

import sqlite3

from conftest import act, make_production, raises_code
from promptbook.action_items import create_item
from promptbook.assignments import create_assignment, creative_team, royalty_due
from promptbook.budgets import create_line, set_line_status, update_line
from promptbook.contracts import contracts_ending, create_contract, set_contract_status
from promptbook.people import Person
from promptbook.people_depth import (
    availability_conflicts,
    create_contact,
    people_with_skill,
    training_expiring,
)
from promptbook.planning import create_milestone, create_readiness, set_readiness_status
from promptbook.productions import Production
from promptbook.rehearsals import schedule_rehearsal
from promptbook.risks import create_risk, set_risk_status
from promptbook.scenes import create_scene
from promptbook.tours import create_tour


def test_depth_refusals(db: sqlite3.Connection, production: Production, person: Person) -> None:
    line = act(create_line, db, production.id, category="set", planned_cents=1000)
    act(set_line_status, db, line.id, status="approved", approved_by="Sam")
    act(set_line_status, db, line.id, status="frozen")
    with raises_code("budget_line_frozen"):
        act(update_line, db, line.id, planned_cents=2000)
    act(
        create_assignment,
        db,
        production.id,
        person_id=person.id,
        responsibility="director",
        fee_cents=1000,
    )
    assert creative_team(db, production.id)[0]["person_name"] == "Ada Lovelace"
    assert royalty_due(db, production.id) == []
    contract = act(create_contract, db, person.id, kind="weekly", ends_on="2027-05-01")
    act(set_contract_status, db, contract.id, status="signed")
    assert contracts_ending(db, as_of="2027-04-01")[0]["kind"] == "weekly"


def test_more_depth_refusals(
    db: sqlite3.Connection, production: Production, person: Person
) -> None:
    other = make_production(db, code="PROD-OTHELLO", title="Othello")
    assert availability_conflicts(db, person.id) == []
    with raises_code("emergency_contact_incomplete"):
        act(create_contact, db, person.id, name="Mum")
    with raises_code("skill_required"):
        people_with_skill(db, skill=" ")
    with raises_code("within_days_invalid"):
        training_expiring(db, as_of="2027-02-01", within_days=9999)
    milestone = act(
        create_milestone,
        db,
        production.id,
        name="Dress",
        due_on="2027-02-20",
        owner_id=person.id,
    )
    assert milestone.owner_id == person.id
    item = act(create_readiness, db, production.id, area="set", item="Trap")
    act(set_readiness_status, db, item.id, status="blocked")
    act(set_readiness_status, db, item.id, status="pending")
    risk = act(create_risk, db, production.id, title="Rain", owner_id=person.id)
    act(set_risk_status, db, risk.id, status="mitigating")
    assert act(create_scene, db, production.id).act_number == 1
    tour = act(create_tour, db, other.id, code="TOUR-X", name="X")
    assert tour.production_id == other.id
    rehearsal = act(
        schedule_rehearsal,
        db,
        other.id,
        rehearsal_on="2027-02-01",
        starts_at="10:00",
        ends_at="12:00",
        called_by="Sam",
    )
    with raises_code("rehearsal_wrong_production"):
        act(create_item, db, production.id, title="Fix", rehearsal_id=rehearsal.id)
