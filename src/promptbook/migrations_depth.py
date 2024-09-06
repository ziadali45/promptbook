"""Depth-era migrations: commissions and later families."""

from __future__ import annotations

MIGRATION_44: tuple[str, ...] = (
    """
    CREATE TABLE commissions (
        id INTEGER PRIMARY KEY,
        code TEXT NOT NULL UNIQUE,
        title TEXT NOT NULL, writer TEXT NOT NULL,
        production_id INTEGER REFERENCES productions (id),
        fee_cents INTEGER NOT NULL DEFAULT 0,
        paid_cents INTEGER NOT NULL DEFAULT 0,
        commissioned_on TEXT, delivery_due_on TEXT,
        status TEXT NOT NULL DEFAULT 'briefed',
        notes TEXT NOT NULL DEFAULT '',
        created_at TEXT NOT NULL, updated_at TEXT NOT NULL
    )""",
    """
    CREATE TABLE commission_instalments (
        id INTEGER PRIMARY KEY,
        commission_id INTEGER NOT NULL
            REFERENCES commissions (id),
        label TEXT NOT NULL, due_on TEXT,
        amount_cents INTEGER NOT NULL DEFAULT 0,
        paid_on TEXT,
        status TEXT NOT NULL DEFAULT 'scheduled',
        notes TEXT NOT NULL DEFAULT '',
        created_at TEXT NOT NULL, updated_at TEXT NOT NULL
    )""",
    "CREATE INDEX instalment_commission_idx"
    " ON commission_instalments (commission_id, status)",
)
