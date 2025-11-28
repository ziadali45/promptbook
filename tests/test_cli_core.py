"""CLI exit-code contract and record primitives."""

from __future__ import annotations

import sqlite3

import pytest

from conftest import CliRunner, act, raises_code
from promptbook.cli_core import require_conn
from promptbook.errors import PromptbookError
from promptbook.family import Family
from promptbook.people import Person
from promptbook.productions import Production
from promptbook.record import filtered_page, get_record
from promptbook.reporting import grouped_count


def test_cli_exit_codes(cli: CliRunner) -> None:
    cli.ok("init")
    error = cli.fails(1, "productions", "show", "--id", "999")
    assert error["error"] == "production_not_found"
    cli.ok(
        "productions",
        "add",
        "--code",
        "PROD-A",
        "--title",
        "A",
    )
    error = cli.fails(
        1,
        "productions",
        "add",
        "--code",
        "PROD-A",
        "--title",
        "B",
    )
    assert error["error"] == "production_exists"
    error = cli.fails(
        2,
        "productions",
        "add",
        "--code",
        "bad code",
        "--title",
        "B",
    )
    assert error["error"] == "code_invalid"
    metrics = cli.ok("metrics")
    assert "promptbook_commands_total" in metrics["metrics"]


def test_require_conn() -> None:
    with pytest.raises(PromptbookError) as caught:
        require_conn(None)
    assert caught.value.code == "database_required"


def test_record_primitives(db: sqlite3.Connection, person: Person) -> None:
    found = get_record(db, "people", Person, "person", "PER-ADA", column="code")
    assert found.id == person.id
    with raises_code("unknown_column"):
        get_record(db, "people", Person, "person", 1, column="secret")
    with raises_code("unknown_column"):
        filtered_page(db, "people", Person, order_by="secret")
    with raises_code("paging_invalid"):
        filtered_page(db, "people", Person, limit=0)
    with raises_code("paging_invalid"):
        filtered_page(db, "people", Person, offset=-1)
    with raises_code("kind_invalid"):
        filtered_page(db, "people", Person, choices={"kind": ("star", ("actor",))})
    page = filtered_page(
        db,
        "people",
        Person,
        equals={"code": "PER-ADA"},
        flags={"active": True},
    )
    assert page.total == 1


def test_family_active_and_update_noop(db: sqlite3.Connection, production: Production) -> None:
    family = Family("productions", type(production), "production")
    same = family.active(db, production.id, "sam", True)
    assert same.active == 1
    unchanged = family.update(db, production.id, {}, "sam")
    assert unchanged.id == production.id
    with raises_code("unknown_column"):
        grouped_count(db, "people", "secret", "people")
    rows = grouped_count(db, "people", "kind", "people", active_only=False)
    assert rows == []


def test_cli_update_and_set_active(cli: CliRunner) -> None:
    cli.ok("init")
    person = cli.ok(
        "people",
        "add",
        "--code",
        "PER-ADA",
        "--name",
        "Ada",
    )
    updated = cli.ok(
        "people",
        "update",
        "--id",
        str(person["id"]),
        "--email",
        "ada@example.org",
    )
    assert updated["email"] == "ada@example.org"
    inactive = cli.ok(
        "people",
        "set-active",
        "--id",
        str(person["id"]),
        "--active",
        "no",
    )
    assert inactive["active"] == 0


def test_run_without_handler_and_unhealthy(
    capsys: pytest.CaptureFixture[str],
) -> None:
    import argparse

    from promptbook.cli_core import run
    from promptbook.errors import PromptbookError
    from promptbook.store import init_db

    parser = argparse.ArgumentParser()
    assert run([], parser, init_db) == 2
    capsys.readouterr()
    parser.add_argument("--database", default=":memory:")
    sub = parser.add_subparsers(dest="command")
    sick = sub.add_parser("sick")
    sick.set_defaults(handler=lambda a, c: {"status": "unhealthy"})
    assert run(["sick"], parser, init_db) == 1
    capsys.readouterr()
    boom = sub.add_parser("boom")

    def explode(args: object, conn: object) -> None:
        raise PromptbookError("boom", "exploded")

    boom.set_defaults(handler=explode)
    assert run(["boom"], parser, init_db) == 1
    assert "boom" in capsys.readouterr().err


def test_family_branch_refusals(
    db: sqlite3.Connection, production: Production, person: Person
) -> None:
    from promptbook.roles import create_role, list_roles

    role = act(create_role, db, production.id, code="ROLE-X", name="X")
    assert role.kind == "supporting"
    assert role.billing_order == 100
    assert list_roles(db, production.id).total == 1
    family = Family("people", Person, "person")
    lister = family.lister("code")
    with pytest.raises(TypeError, match="unexpected filters"):
        lister(db, surprise=True)
    child = family.child_lister(lambda conn, pid: None, "id", "code")
    with pytest.raises(TypeError, match="status filter"):
        child(db, 1, status="accepted")
    updater = family.updater(
        {"name": ("text", 120), "notes": ("optional_text", 100)},
        drop=("notes",),
    )
    updated = updater(db, person.id, actor="sam", name="Ada Byron")
    assert updated.name == "Ada Byron"


def test_cli_core_reports(cli: CliRunner) -> None:
    cli.ok("init")
    created = cli.ok(
        "productions",
        "add",
        "--code",
        "PROD-A",
        "--title",
        "A",
        "--opens-on",
        "2027-03-01",
        "--closes-on",
        "2027-03-20",
    )
    production_id = str(created["id"])
    health = cli.ok("productions", "health", "--id", production_id, "--as-of", "2027-02-15")
    assert health["code"] == "PROD-A"
    position = cli.ok("productions", "cash-position", "--id", production_id)
    assert position["gross_cents"] == 0
    takings = cli.ok(
        "productions", "daily-takings", "--since", "2027-02-01", "--until", "2027-02-28"
    )
    assert takings == []


def test_doctor_report_clean_database(cli: CliRunner) -> None:
    cli.ok("init")
    report = cli.ok("doctor", "--as-of", "2027-02-15")
    assert report["healthy"] is True
    assert report["attention_needed"] == 0
    assert report["findings"]["foreign_key_violations"] == 0
    assert report["findings"]["overdue_cents"] == 0


def test_cli_pattern_reports(cli: CliRunner) -> None:
    cli.ok("init")
    created = cli.ok(
        "productions",
        "add",
        "--code",
        "PROD-B",
        "--title",
        "B",
        "--opens-on",
        "2027-03-01",
        "--closes-on",
        "2027-03-20",
    )
    production_id = str(created["id"])
    split = cli.ok("productions", "matinee-split", "--id", production_id)
    assert split["performances"] == 0
    concentration = cli.ok("productions", "concentration", "--id", production_id)
    assert concentration["categories"] == 0
    call_times = cli.ok("productions", "call-times", "--id", production_id)
    assert call_times["rehearsals"] == 0
    repeat = cli.ok("productions", "repeat-rate", "--since", "2027-02-01", "--until", "2027-02-28")
    assert repeat["buyers"] == 0
    bands = cli.ok("productions", "invoice-bands")
    assert bands[0]["band"] == "under_100"
    weekdays = cli.ok("productions", "posting-weekdays")
    assert weekdays[0]["weekday"] == "Monday"
