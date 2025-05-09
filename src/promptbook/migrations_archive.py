"""Archive-era migrations: archive boxes and later families."""

from __future__ import annotations

MIGRATION_61: tuple[str, ...] = (
    """
    CREATE TABLE archive_boxes (
        id INTEGER PRIMARY KEY,
        code TEXT NOT NULL UNIQUE,
        production_id INTEGER REFERENCES productions (id),
        label TEXT NOT NULL,
        location TEXT NOT NULL DEFAULT '',
        item_count INTEGER NOT NULL DEFAULT 0,
        sealed_on TEXT,
        status TEXT NOT NULL DEFAULT 'open',
        notes TEXT NOT NULL DEFAULT '',
        created_at TEXT NOT NULL, updated_at TEXT NOT NULL
    )""",
    """
    CREATE TABLE archive_loans (
        id INTEGER PRIMARY KEY,
        box_id INTEGER NOT NULL REFERENCES archive_boxes (id),
        borrower TEXT NOT NULL,
        loaned_on TEXT NOT NULL,
        due_on TEXT NOT NULL,
        returned_on TEXT,
        status TEXT NOT NULL DEFAULT 'on_loan',
        notes TEXT NOT NULL DEFAULT '',
        created_at TEXT NOT NULL, updated_at TEXT NOT NULL
    )""",
    "CREATE INDEX archive_loan_idx ON archive_loans (box_id, status, due_on)",
)
