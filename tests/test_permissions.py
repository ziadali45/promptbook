"""Actor roles and segregation of duties."""

from __future__ import annotations

import sqlite3

from conftest import CliRunner, act, raises_code
from promptbook.permissions import (
    check_segregation,
    grant_role,
    require_role,
    role_holders,
    roles_for,
    set_actor_role_active,
)


def test_role_grants(db: sqlite3.Connection) -> None:
    grant = act(grant_role, db, subject="jo", role="finance")
    assert grant.granted_by == "sam"
    assert roles_for(db, "jo") == ["finance"]
    require_role(db, "jo", "finance")
    with raises_code("role_required"):
        require_role(db, "jo", "admin")
    with raises_code("role_exists"):
        act(grant_role, db, subject="jo", role="finance")
    with raises_code("role_self_grant"):
        act(grant_role, db, subject="sam", role="admin")
    act(set_actor_role_active, db, grant.id, active=False)
    assert roles_for(db, "jo") == []
    act(grant_role, db, subject="jo", role="finance")
    assert role_holders(db)[0]["actors"] == "jo"


def test_segregation_and_cli(db: sqlite3.Connection, cli: CliRunner) -> None:
    check_segregation("sam", "jo")
    with raises_code("segregation_of_duties"):
        check_segregation("sam", "sam")
    created = cli.ok("actor-roles", "add", "--subject", "jo", "--role", "viewer")
    assert created["granted_by"] == "cli"
    assert cli.ok("actor-roles", "holders")["items"][0]["role"] == "viewer"
    assert cli.ok("actor-roles", "for-actor", "--actor", "jo")["total"] == 1
