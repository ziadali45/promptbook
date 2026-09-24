"""SQLite store: connections, migrations, audit, row helpers.

Identifiers interpolated into SQL come only from the closed
``TABLES`` allowlist; every value is a bound parameter. Each
multi-row write runs in one transaction via ``mutation``.
"""

from __future__ import annotations

import hashlib
import os
import sqlite3
import stat
from collections.abc import Iterator, Mapping
from contextlib import contextmanager
from pathlib import Path
from typing import Any

from promptbook.errors import PromptbookError, conflict
from promptbook.migrations import MIGRATIONS
from promptbook.observability import get_logger, record_mutation
from promptbook.tables import TABLES
from promptbook.timeutil import now_stamp

_log = get_logger("promptbook.store")

Conn = sqlite3.Connection
Stamp = str | None


def connect(path: str) -> Conn:
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def _check_columns(table: str, values: Mapping[str, Any]) -> None:
    allowed = TABLES.get(table)
    if allowed is None:
        raise PromptbookError("unknown_table", f"unknown table {table}")
    unknown = sorted(set(values) - set(allowed))
    if unknown:
        raise PromptbookError(
            "unknown_column", f"unknown columns for {table}: {', '.join(unknown)}"
        )


def schema_version(conn: Conn) -> int:
    row = conn.execute(
        "SELECT name FROM sqlite_master WHERE type = 'table' AND name = 'schema_migrations'"
    ).fetchone()
    if row is None:
        return 0
    version = conn.execute("SELECT COALESCE(MAX(version), 0) FROM schema_migrations").fetchone()[0]
    return int(version)


def migration_checksum(name: str, statements: tuple[str, ...]) -> str:
    """Stable checksum for one shipped migration."""
    digest = hashlib.sha256()
    digest.update(name.encode("utf-8"))
    for statement in statements:
        digest.update(b"\0")
        digest.update(statement.encode("utf-8"))
    return digest.hexdigest()


def _verify_migration_checksums(conn: Conn) -> None:
    columns = {
        str(row[1]) for row in conn.execute("PRAGMA table_info(schema_migrations)").fetchall()
    }
    if "checksum" not in columns:
        conn.execute("ALTER TABLE schema_migrations ADD COLUMN checksum TEXT")
    recorded = {
        int(row[0]): (str(row[1]), row[2])
        for row in conn.execute("SELECT version, name, checksum FROM schema_migrations").fetchall()
    }
    for version, name, statements in MIGRATIONS:
        if version not in recorded:
            continue
        recorded_name, recorded_checksum = recorded[version]
        expected_checksum = migration_checksum(name, statements)
        if recorded_name != name or (
            recorded_checksum is not None and recorded_checksum != expected_checksum
        ):
            raise conflict(
                "migration_checksum_mismatch",
                f"recorded migration {version} does not match the shipped migration",
            )
        if recorded_checksum is None:
            conn.execute(
                "UPDATE schema_migrations SET checksum = ? WHERE version = ?",
                (expected_checksum, version),
            )
    conn.commit()


def apply_migrations(conn: Conn) -> int:
    current = schema_version(conn)
    latest = MIGRATIONS[-1][0]
    if current > latest:
        raise conflict("database_too_new", f"database schema {current} is newer than {latest}")
    conn.execute(
        "CREATE TABLE IF NOT EXISTS schema_migrations ("
        "version INTEGER PRIMARY KEY, name TEXT NOT NULL,"
        " applied_at TEXT NOT NULL, checksum TEXT)"
    )
    _verify_migration_checksums(conn)
    for version, name, statements in MIGRATIONS:
        if version <= current:
            continue
        with conn:
            for statement in statements:
                conn.execute(statement)
            conn.execute(
                "INSERT INTO schema_migrations"
                " (version, name, applied_at, checksum) VALUES (?, ?, ?, ?)",
                (version, name, now_stamp(), migration_checksum(name, statements)),
            )
    return schema_version(conn)


def init_db(path: str) -> Conn:
    p = Path(path).expanduser()
    if path != ":memory:" and p.exists():
        if p.is_symlink():
            raise PromptbookError("database_symlink", "database path is a symlink")
        if os.name != "nt":
            mode = p.stat().st_mode
            if mode & (stat.S_IROTH | stat.S_IWOTH):
                raise PromptbookError("database_world_readable", "database is world-readable")
    parent = p.parent
    if str(parent) not in ("", "."):
        parent.mkdir(parents=True, exist_ok=True)
    conn = connect(path)
    apply_migrations(conn)
    if path != ":memory:":
        p.chmod(0o600)
    return conn


def require_database(conn: Conn) -> None:
    if schema_version(conn) == 0:
        raise conflict("database_not_initialised", "database is not initialised")


def integrity_ok(conn: Conn) -> bool:
    row = conn.execute("PRAGMA integrity_check").fetchone()
    return bool(row) and row[0] == "ok"


def audit_event(
    conn: Conn,
    actor: str,
    stamp: str,
    action: str,
    entity: str,
    entity_id: int | None,
    detail: str = "",
) -> None:
    conn.execute(
        "INSERT INTO audit_log"
        " (actor, action, entity, entity_id, detail, created_at)"
        " VALUES (?, ?, ?, ?, ?, ?)",
        (actor, action, entity, entity_id, detail, stamp),
    )


@contextmanager
def mutation(conn: Conn, actor: str, now: Stamp = None) -> Iterator[tuple[str, str]]:
    """One transaction per multi-row write, with an actor stamp.

    The outer mutation takes the write lock up front with
    ``BEGIN IMMEDIATE`` so check-then-write guards inside it
    are atomic against other writers. Nested mutations join
    the outer transaction through a savepoint instead of
    committing early.
    """
    if not actor or not actor.strip():
        raise PromptbookError("actor_required", "actor is required")
    stamp = now or now_stamp()
    if conn.in_transaction:
        conn.execute("SAVEPOINT promptbook_mutation")
        try:
            yield actor.strip(), stamp
        except BaseException:
            conn.execute("ROLLBACK TO promptbook_mutation")
            conn.execute("RELEASE promptbook_mutation")
            raise
        conn.execute("RELEASE promptbook_mutation")
        return
    conn.execute("BEGIN IMMEDIATE")
    try:
        yield actor.strip(), stamp
    except BaseException:
        conn.rollback()
        raise
    conn.commit()


def insert_row(conn: Conn, table: str, values: Mapping[str, Any]) -> int:
    _check_columns(table, values)
    if not values:
        raise PromptbookError("insert_empty", f"refusing empty insert into {table}")
    columns = ", ".join(values)
    placeholders = ", ".join("?" for _ in values)
    cursor = conn.execute(
        f"INSERT INTO {table} ({columns}) VALUES ({placeholders})", tuple(values.values())
    )
    record_mutation(table)
    return int(cursor.lastrowid or 0)


def update_row(conn: Conn, table: str, row_id: int, values: Mapping[str, Any]) -> None:
    _check_columns(table, values)
    if not values or "id" in values:
        raise PromptbookError("update_invalid", f"refusing update of {table} id={row_id}")
    assignments = ", ".join(f"{column} = ?" for column in values)
    conn.execute(f"UPDATE {table} SET {assignments} WHERE id = ?", (*values.values(), row_id))


def query_dicts(conn: Conn, sql: str, params: tuple[Any, ...] = ()) -> list[dict[str, Any]]:
    return [dict(row) for row in conn.execute(sql, params)]
