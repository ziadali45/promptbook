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


def test_admin_bypass_and_invalid_role(db: sqlite3.Connection) -> None:
    act(grant_role, db, subject="ada", role="admin")
    require_role(db, "ada", "finance")
    require_role(db, "ada", "technical")
    with raises_code("role_invalid"):
        require_role(db, "ada", "superuser")
    with raises_code("actor_required"):
        check_segregation("", "jo")
    holders = role_holders(db)
    assert holders[0]["role"] == "admin"
    assert holders[0]["holders"] == 1


def test_role_regrant_after_revoke(db: sqlite3.Connection) -> None:
    grant = act(grant_role, db, subject="jo", role="box_office")
    act(set_actor_role_active, db, grant.id, active=False)
    assert roles_for(db, "jo") == []
    again = act(grant_role, db, subject="jo", role="box_office")
    assert again.id == grant.id
    assert again.active == 1
    assert roles_for(db, "jo") == ["box_office"]
    require_role(db, "jo", "box_office")


def test_segregation_trims_names() -> None:
    check_segregation(" sam ", "jo")
    with raises_code("segregation_of_duties"):
        check_segregation("sam", " sam ")
