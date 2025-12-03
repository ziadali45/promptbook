"""Props and costumes: registers, assignments, fittings."""

from __future__ import annotations

import sqlite3

from conftest import (
    ACTOR,
    NOW,
    act,
    make_role,
    raises_code,
)
from promptbook.costumes import (
    cleaning_queue,
    cleaning_summary,
    costume_plot,
    create_costume,
    get_costume,
    list_costumes,
    list_fittings,
    schedule_fitting,
    set_fitting_status,
)
from promptbook.people import Person
from promptbook.productions import Production
from promptbook.props import (
    assign_prop,
    condition_summary,
    create_prop,
    get_assignment,
    get_prop,
    list_assignments,
    list_props,
    prop_readiness,
    set_assignment_status,
)


def test_prop_register_and_assignment(db: sqlite3.Connection, production: Production) -> None:
    prop = create_prop(
        db,
        actor=ACTOR,
        now=NOW,
        code="PROP-SKULL",
        name="Skull",
        category="hand_prop",
        quantity=2,
        location="Props store A",
        replacement_cost_cents="45.00",
    )
    assert get_prop(db, prop.id).replacement_cost_cents == 4500
    assert list_props(db, condition="good").total == 1
    assignment = act(
        assign_prop,
        db,
        prop.id,
        production.id,
        scene="5.1",
        quantity=2,
        needed_on="2027-02-15",
    )
    assert assignment.status == "reserved"
    with raises_code("prop_unavailable"):
        act(assign_prop, db, prop.id, production.id, quantity=1)
    act(set_assignment_status, db, assignment.id, status="checked_out")
    act(
        set_assignment_status,
        db,
        assignment.id,
        status="returned",
        returned_on="2027-03-21",
    )
    assert get_assignment(db, assignment.id).returned_on == "2027-03-21"
    assert list_assignments(db, production.id, status="returned").total == 1
    readiness = prop_readiness(db, production.id)
    assert readiness[0]["prop_code"] == "PROP-SKULL"
    assert condition_summary(db)[0]["props"] == 1
    with raises_code("prop_assignment_transition_invalid"):
        act(set_assignment_status, db, assignment.id, status="checked_out")


def test_costume_register_and_fitting(
    db: sqlite3.Connection, production: Production, person: Person
) -> None:
    role = make_role(db, production.id)
    costume = create_costume(
        db,
        actor=ACTOR,
        now=NOW,
        code="COS-CLOAK",
        name="Black cloak",
        size="M",
        period="Elizabethan",
        cleaning_state="needs_cleaning",
        cost_cents="320.00",
    )
    assert get_costume(db, costume.id).cost_cents == 32000
    assert list_costumes(db, condition="good").total == 1
    assert cleaning_queue(db)[0]["code"] == "COS-CLOAK"
    assert cleaning_summary(db)[0]["costumes"] == 1
    fitting = act(
        schedule_fitting,
        db,
        costume.id,
        person.id,
        production.id,
        fitting_on="2027-02-10",
        role_id=role.id,
        due_on="2027-02-20",
        measurements="chest 96cm",
    )
    assert fitting.status == "scheduled"
    act(set_fitting_status, db, fitting.id, status="fitted")
    act(set_fitting_status, db, fitting.id, status="alterations")
    act(set_fitting_status, db, fitting.id, status="ready")
    assert list_fittings(db, production.id, status="ready").total == 1
    plot = costume_plot(db, production.id)
    assert plot[0]["costume_code"] == "COS-CLOAK"
    assert plot[0]["role_name"] == "Hamlet"
    with raises_code("costume_fitting_transition_invalid"):
        act(set_fitting_status, db, fitting.id, status="fitted")
