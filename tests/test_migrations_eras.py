"""Migration era modules: contiguity and size caps."""

from __future__ import annotations

from pathlib import Path

from promptbook import (
    migrations_assets,
    migrations_audience,
    migrations_company,
    migrations_depth,
    migrations_finance,
    migrations_foundation,
    migrations_people_touring,
    migrations_production,
    migrations_technical,
)
from promptbook.migrations import MIGRATIONS

ERA_MODULES = (
    migrations_foundation,
    migrations_production,
    migrations_people_touring,
    migrations_finance,
    migrations_audience,
    migrations_technical,
    migrations_company,
    migrations_assets,
    migrations_depth,
)


def test_migration_versions_are_contiguous_from_one() -> None:
    versions = [version for version, _name, _stmts in MIGRATIONS]
    assert versions == list(range(1, len(MIGRATIONS) + 1))
    assert all(statements for _v, _n, statements in MIGRATIONS)
    assert all(name.strip() for _v, name, _s in MIGRATIONS)


def test_era_modules_stay_within_size_cap() -> None:
    for module in ERA_MODULES:
        path = Path(module.__file__ or "")
        lines = path.read_text(encoding="utf-8").splitlines()
        assert len(lines) <= 330, path.name


def test_upgrade_from_older_schema_preserves_rows() -> None:
    """A database stopped at migration 40 upgrades in place."""
    import sqlite3

    from promptbook.store import apply_migrations, connect, schema_version

    conn = connect(":memory:")
    conn.execute(
        "CREATE TABLE schema_migrations ("
        "version INTEGER PRIMARY KEY, name TEXT NOT NULL,"
        " applied_at TEXT NOT NULL)"
    )
    for version, name, statements in MIGRATIONS:
        if version > 40:
            break
        for statement in statements:
            conn.execute(statement)
        conn.execute(
            "INSERT INTO schema_migrations VALUES (?, ?, '2027-01-01')",
            (version, name),
        )
    conn.execute(
        "INSERT INTO access_keys (code, label, created_at, updated_at)"
        " VALUES ('KEY-OLD', 'Old stage door', '2027-01-01', '2027-01-01')"
    )
    conn.commit()
    assert schema_version(conn) == 40
    assert apply_migrations(conn) == MIGRATIONS[-1][0]
    kept = conn.execute("SELECT label FROM access_keys WHERE code = 'KEY-OLD'").fetchone()
    assert kept[0] == "Old stage door"
    for table in ("vehicles", "vehicle_bookings", "media_assets", "media_usages"):
        found = conn.execute(
            "SELECT name FROM sqlite_master WHERE type = 'table' AND name = ?",
            (table,),
        ).fetchone()
        assert found is not None, table
    assert isinstance(conn, sqlite3.Connection)
