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
from promptbook.roles import (
    get_role,
    list_roles,
    role_summary,
    set_role_active,
    update_role,
)


def test_role_register(db: sqlite3.Connection) -> None:
    production = make_production(db)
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
