"""Shared fixtures: in-memory database and factories."""

from __future__ import annotations

import json
import sqlite3
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path
from typing import Any

import pytest

from promptbook.cli import main
from promptbook.errors import PromptbookError
from promptbook.people import Person, create_person
from promptbook.performances import schedule_performance
from promptbook.productions import Production, create_production
from promptbook.roles import Role, create_role
from promptbook.store import init_db, insert_row
from promptbook.tables import TABLES
from promptbook.venues import create_venue

ACTOR = "sam"
NOW = "2027-01-01T09:00:00+00:00"


@pytest.fixture()
def db() -> Iterator[sqlite3.Connection]:
    conn = init_db(":memory:")
    yield conn
    conn.close()


@pytest.fixture()
def show(db: sqlite3.Connection) -> Production:
    """One Hamlet production, the common core-test setup."""
    return make_production(db)


@pytest.fixture()
def production(show: Production) -> Production:
    """Alias for tests that name the Hamlet fixture production."""
    return show


@pytest.fixture()
def person(db: sqlite3.Connection) -> Person:
    """One Ada Lovelace person, the common people-test setup."""
    return make_person(db)


def act(fn: Any, conn: sqlite3.Connection, *args: Any, **values: Any) -> Any:
    values.setdefault("actor", ACTOR)
    values.setdefault("now", NOW)
    return fn(conn, *args, **values)


@contextmanager
def raises_code(code: str) -> Iterator[None]:
    with pytest.raises(PromptbookError) as caught:
        yield
    assert caught.value.code == code


def refuses(code: str, fn: Any, conn: sqlite3.Connection, *args: Any, **values: Any) -> None:
    """Assert an actor call is refused with exactly this error code."""
    with raises_code(code):
        act(fn, conn, *args, **values)


def make_production(conn: sqlite3.Connection, **overrides: object) -> Production:
    values: dict[str, object] = {
        "code": "PROD-HAMLET",
        "title": "Hamlet",
        "playwright": "William Shakespeare",
        "opens_on": "2027-03-01",
        "closes_on": "2027-03-20",
    }
    values.update(overrides)
    return create_production(conn, actor=ACTOR, now=NOW, **values)


def make_person(conn: sqlite3.Connection, **overrides: object) -> Person:
    values: dict[str, object] = {
        "code": "PER-ADA",
        "name": "Ada Lovelace",
        "kind": "actor",
    }
    values.update(overrides)
    return create_person(conn, actor=ACTOR, now=NOW, **values)


def make_role(conn: sqlite3.Connection, production_id: int, **overrides: object) -> Role:
    values: dict[str, object] = {
        "code": "ROLE-HAMLET",
        "name": "Hamlet",
        "kind": "principal",
        "billing_order": 1,
    }
    values.update(overrides)
    return create_role(conn, production_id, actor=ACTOR, now=NOW, **values)


class CliRunner:
    """Drive the real parser against a temporary database."""

    def __init__(self, database: Path, capsys: pytest.CaptureFixture[str]) -> None:
        self.database = str(database)
        self.capsys = capsys

    def run(self, *args: str) -> tuple[int, Any, str]:
        code = main(["--database", self.database, *args])
        captured = self.capsys.readouterr()
        payload = json.loads(captured.out) if captured.out.strip() else None
        return code, payload, captured.err

    def ok(self, *args: str) -> Any:
        code, payload, err = self.run(*args)
        assert code == 0, err
        return payload

    def fails(self, expected: int, *args: str) -> dict[str, Any]:
        code, _payload, err = self.run(*args)
        assert code == expected, err
        return json.loads(err)


@pytest.fixture()
def cli(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> CliRunner:
    return CliRunner(tmp_path / "promptbook.db", capsys)


def make_performance(conn: sqlite3.Connection, *, capacity: int = 10) -> tuple[int, int]:
    """A production, a venue, and one scheduled performance."""
    production = make_production(conn)
    venue = create_venue(
        conn,
        actor=ACTOR,
        now=NOW,
        code="VEN-GRAND",
        name="Grand",
        capacity=capacity,
    )
    performance = schedule_performance(
        conn,
        production.id,
        venue.id,
        actor=ACTOR,
        now=NOW,
        performance_on="2027-03-01",
        starts_at="19:30",
        doors_at="19:00",
    )
    return production.id, performance.id


def seed_row(conn: sqlite3.Connection, table: str, **values: Any) -> int:
    """Insert one report-fixture row with fixed timestamps.

    Analytics tests seed the exact rows a report aggregates;
    domain-rule tests still go through the real creators.
    """
    columns = TABLES.get(table, ())
    if "created_at" in columns:
        values.setdefault("created_at", NOW)
    if "updated_at" in columns:
        values.setdefault("updated_at", NOW)
    return insert_row(conn, table, values)
