"""Append-only schema migrations, contiguous from 1."""

from __future__ import annotations

MIGRATION_1 = (
    """
    CREATE TABLE audit_log (
        id INTEGER PRIMARY KEY, actor TEXT NOT NULL,
        action TEXT NOT NULL, entity TEXT NOT NULL,
        entity_id INTEGER, detail TEXT NOT NULL DEFAULT '',
        created_at TEXT NOT NULL
    )
    """,
    """
    CREATE TABLE productions (
        id INTEGER PRIMARY KEY, code TEXT NOT NULL UNIQUE,
        title TEXT NOT NULL, playwright TEXT NOT NULL DEFAULT '',
        status TEXT NOT NULL DEFAULT 'planned',
        opens_on TEXT, closes_on TEXT,
        notes TEXT NOT NULL DEFAULT '',
        active INTEGER NOT NULL DEFAULT 1,
        created_at TEXT NOT NULL, updated_at TEXT NOT NULL
    )
    """,
    """
    CREATE TABLE people (
        id INTEGER PRIMARY KEY, code TEXT NOT NULL UNIQUE,
        name TEXT NOT NULL, kind TEXT NOT NULL DEFAULT 'actor',
        email TEXT NOT NULL DEFAULT '',
        phone TEXT NOT NULL DEFAULT '',
        notes TEXT NOT NULL DEFAULT '',
        active INTEGER NOT NULL DEFAULT 1,
        created_at TEXT NOT NULL, updated_at TEXT NOT NULL
    )
    """,
    """
    CREATE TABLE rehearsals (
        id INTEGER PRIMARY KEY,
        production_id INTEGER NOT NULL
            REFERENCES productions (id),
        rehearsal_on TEXT NOT NULL, starts_at TEXT NOT NULL,
        ends_at TEXT NOT NULL, venue TEXT NOT NULL DEFAULT '',
        called_by TEXT NOT NULL, focus TEXT NOT NULL DEFAULT '',
        notes TEXT NOT NULL DEFAULT '',
        created_at TEXT NOT NULL, updated_at TEXT NOT NULL
    )
    """,
    "CREATE INDEX rehearsal_idx ON rehearsals"
    " (production_id, rehearsal_on)",
)

MIGRATIONS: tuple[tuple[int, str, tuple[str, ...]], ...] = (
    (1, "audit productions people rehearsals", MIGRATION_1),
)
