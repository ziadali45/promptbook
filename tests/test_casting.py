"""Roles and castings: offers, acceptance rules, boards."""

from __future__ import annotations

import sqlite3

from conftest import act, make_person, make_production, make_role, raises_code
from promptbook.castings import (
    casting_board,
    casting_summary,
    create_casting,
    get_casting,
    list_castings,
    person_commitments,
    set_casting_status,
    uncast_roles,
    update_casting,
)
from promptbook.people import Person
from promptbook.productions import Production
from promptbook.roles import (
    get_role,
    list_roles,
    role_summary,
    set_role_active,
    update_role,
)


def test_role_register(db: sqlite3.Connection, production: Production) -> None:
    role = make_role(db, production.id)
    assert get_role(db, role.id).kind == "principal"
    assert list_roles(db, production.id).total == 1
    with raises_code("role_exists"):
        make_role(db, production.id)
    other = make_production(db, code="PROD-OTHER", title="Other")
    twin = make_role(db, other.id)
    assert twin.code == role.code
    act(update_role, db, role.id, description="Prince of Denmark")
    assert get_role(db, role.id).description == "Prince of Denmark"
    assert role_summary(db, production.id)[0]["roles"] == 1
    act(set_role_active, db, role.id, active=False)
    assert role_summary(db, production.id) == []


def test_casting_offer_and_accept(
    db: sqlite3.Connection, production: Production, person: Person
) -> None:
    role = make_role(db, production.id)
    assert uncast_roles(db, production.id)[0]["code"] == "ROLE-HAMLET"
    casting = act(create_casting, db, role.id, person.id, fee_cents="2500.00")
    assert casting.status == "offered"
    assert casting.fee_cents == 250000
    with raises_code("casting_exists"):
        act(create_casting, db, role.id, person.id)
    act(update_casting, db, casting.id, notes="confirmed by phone")
    assert get_casting(db, casting.id).notes == "confirmed by phone"
    act(set_casting_status, db, casting.id, status="accepted")
    assert list_castings(db, role.id, status="accepted").total == 1
    assert uncast_roles(db, production.id) == []
    board = casting_board(db, production.id)
    assert board[0]["person_name"] == "Ada Lovelace"
    summary = casting_summary(db, production.id)
    assert summary[0]["fee_cents"] == 250000
    commitments = person_commitments(db, person.id)
    assert commitments[0]["role_code"] == "ROLE-HAMLET"
    with raises_code("casting_transition_invalid"):
        act(set_casting_status, db, casting.id, status="offered")
    with raises_code("casting_status_invalid"):
        act(set_casting_status, db, casting.id, status="starred")


def test_casting_conflicts_and_covers(db: sqlite3.Connection, production: Production) -> None:
    hamlet = make_role(db, production.id)
    claudius = make_role(
        db,
        production.id,
        code="ROLE-CLAUDIUS",
        name="Claudius",
        billing_order=2,
    )
    ada = make_person(db)
    grace = make_person(db, code="PER-GRACE", name="Grace Hopper")
    first = act(create_casting, db, hamlet.id, ada.id)
    act(set_casting_status, db, first.id, status="accepted")
    rival = act(create_casting, db, hamlet.id, grace.id)
    with raises_code("role_already_cast"):
        act(set_casting_status, db, rival.id, status="accepted")
    act(set_casting_status, db, rival.id, status="declined")
    cover = act(create_casting, db, hamlet.id, grace.id, is_cover=True)
    act(set_casting_status, db, cover.id, status="accepted")
    assert get_casting(db, cover.id).is_cover == 1
    second_principal = act(create_casting, db, claudius.id, ada.id)
    with raises_code("person_double_cast"):
        act(set_casting_status, db, second_principal.id, status="accepted")
    with raises_code("casting_transition_invalid"):
        act(set_casting_status, db, rival.id, status="accepted")
    act(set_casting_status, db, first.id, status="withdrawn")
    assert uncast_roles(db, production.id)[0]["code"] == "ROLE-HAMLET"
