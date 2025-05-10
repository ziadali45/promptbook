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


MIGRATION_62: tuple[str, ...] = (
    """
    CREATE TABLE utility_meters (
        id INTEGER PRIMARY KEY,
        code TEXT NOT NULL UNIQUE,
        venue_id INTEGER REFERENCES venues (id),
        kind TEXT NOT NULL,
        unit TEXT NOT NULL,
        supplier TEXT NOT NULL DEFAULT '',
        account_reference TEXT NOT NULL DEFAULT '',
        last_reading INTEGER NOT NULL DEFAULT 0,
        last_read_on TEXT,
        status TEXT NOT NULL DEFAULT 'active',
        notes TEXT NOT NULL DEFAULT '',
        created_at TEXT NOT NULL, updated_at TEXT NOT NULL
    )""",
    """
    CREATE TABLE meter_readings (
        id INTEGER PRIMARY KEY,
        meter_id INTEGER NOT NULL REFERENCES utility_meters (id),
        read_on TEXT NOT NULL,
        reading_value INTEGER NOT NULL,
        usage_units INTEGER NOT NULL DEFAULT 0,
        cost_cents INTEGER NOT NULL DEFAULT 0,
        status TEXT NOT NULL DEFAULT 'recorded',
        notes TEXT NOT NULL DEFAULT '',
        created_at TEXT NOT NULL, updated_at TEXT NOT NULL
    )""",
    "CREATE INDEX meter_reading_idx ON meter_readings (meter_id, read_on)",
)
