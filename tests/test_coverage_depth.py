"""Refusal branches in depth families."""

from __future__ import annotations

import sqlite3

from conftest import act, make_person, make_production, raises_code
from promptbook.assignments import create_assignment, creative_team, royalty_due
from promptbook.budgets import create_line, set_line_status, update_line
from promptbook.contracts import contracts_ending, create_contract, set_contract_status


def test_depth_refusals(db: sqlite3.Connection) -> None:
    production = make_production(db)
    person = make_person(db)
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
