"""Grade-60 fixes: registry, schema allowlist, search literals."""

from __future__ import annotations

import sqlite3

from conftest import make_production, raises_code
from promptbook.cli import _GROUPS, build_parser
from promptbook.search import search_registers
from promptbook.store import apply_migrations
from promptbook.tables import TABLES


def test_cli_groups_and_leaves_resolve() -> None:
    parser = build_parser()
    command_choices: dict[str, object] = {}
    for action in parser._actions:
        choices = getattr(action, "choices", None)
        if isinstance(choices, dict):
            command_choices.update(choices)
    group_names = [name for name, _help_text, _leaves in _GROUPS]
    assert len(group_names) == len(set(group_names))
    for group_name, _help_text, leaves in _GROUPS:
        assert group_name in command_choices
        leaf_names = [leaf[0] for leaf in leaves]
        assert len(leaf_names) == len(set(leaf_names)), group_name
        for _leaf_name, _leaf_help, handler, _configure in leaves:
            assert callable(handler), group_name


def test_tables_allowlist_covers_schema(db: sqlite3.Connection) -> None:
    schema_tables = {
        str(row[0])
        for row in db.execute(
            "SELECT name FROM sqlite_master WHERE type = 'table'"
        ).fetchall()
    }
    assert schema_tables - {"schema_migrations", "sqlite_sequence"} == set(TABLES)
    for table, columns in TABLES.items():
        actual_columns = tuple(
            str(row[1]) for row in db.execute(f"PRAGMA table_info({table})").fetchall()
        )
        assert actual_columns == columns, table


def test_search_wildcards_are_literal(db: sqlite3.Connection) -> None:
    make_production(db, code="PROD-PCT", title="100% Show")
    make_production(db, code="PROD-PLAIN", title="100X Show")
    make_production(db, code="PROD-UNDER", title="A_B Show")
    make_production(db, code="PROD-OTHER", title="AXB Show")
    percent_hits = search_registers(db, "100%")
    assert [hit["code"] for hit in percent_hits] == ["PROD-PCT"]
    underscore_hits = search_registers(db, "A_B")
    assert [hit["code"] for hit in underscore_hits] == ["PROD-UNDER"]


def test_migration_checksum_tamper_refused(db: sqlite3.Connection) -> None:
    recorded = db.execute(
        "SELECT checksum FROM schema_migrations WHERE version = 52"
    ).fetchone()
    assert recorded is not None
    assert len(str(recorded[0])) == 64
    db.execute(
        "UPDATE schema_migrations SET checksum = ? WHERE version = 52",
        ("0" * 64,),
    )
    db.commit()
    with raises_code("migration_checksum_mismatch"):
        apply_migrations(db)
