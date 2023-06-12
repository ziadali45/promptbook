"""Availability, skills, contacts, training, contracts."""

from __future__ import annotations

import sqlite3

from conftest import act, make_person, make_production, raises_code
from promptbook.contracts import create_contract, production_contracts, set_contract_status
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


def test_availability_and_skills(db: sqlite3.Connection) -> None:
    person = make_person(db)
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
