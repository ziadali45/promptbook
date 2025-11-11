"""Availability, skills, contacts, training, contracts."""

from __future__ import annotations

import sqlite3

from conftest import act, raises_code
from promptbook.contracts import create_contract, production_contracts, set_contract_status
from promptbook.people import Person
from promptbook.people_depth import (
    create_availability,
    create_contact,
    create_skill,
    create_training,
    list_contacts,
    people_with_skill,
    training_expiring,
    unavailable_on,
)
from promptbook.productions import Production


def test_availability_and_skills(db: sqlite3.Connection, person: Person) -> None:
    act(
        create_availability,
        db,
        person.id,
        starts_on="2027-02-10",
        ends_on="2027-02-12",
        kind="unavailable",
    )
    with raises_code("availability_overlap"):
        act(
            create_availability,
            db,
            person.id,
            starts_on="2027-02-12",
            ends_on="2027-02-14",
            kind="unavailable",
        )
    rows = unavailable_on(db, on="2027-02-11")
    assert rows[0]["person_code"] == "PER-ADA"
    act(create_skill, db, person.id, skill="stage combat", level="expert")
    assert people_with_skill(db, skill="stage combat")[0]["level"] == "expert"


def test_contacts_training_contracts(
    db: sqlite3.Connection, person: Person, production: Production
) -> None:
    first = act(create_contact, db, person.id, name="Mum", phone="555-1", is_primary=True)
    second = act(create_contact, db, person.id, name="Dad", phone="555-2", is_primary=True)
    contacts = {c.id: c for c in list_contacts(db, person.id).items}
    assert contacts[first.id].is_primary == 0
    assert contacts[second.id].is_primary == 1
    act(
        create_training,
        db,
        person.id,
        course="First aid",
        completed_on="2026-03-01",
        expires_on="2027-03-01",
    )
    expiring = training_expiring(db, as_of="2027-02-01", within_days=60)
    assert expiring[0]["course"] == "First aid"
    contract = act(
        create_contract,
        db,
        person.id,
        production_id=production.id,
        kind="weekly",
        fee_cents="900.00",
        starts_on="2027-02-01",
    )
    assert contract.fee_cents == 90000
    act(set_contract_status, db, contract.id, status="signed")
    rows = production_contracts(db, production.id)
    assert rows[0]["status"] == "signed"
