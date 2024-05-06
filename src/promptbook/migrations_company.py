"""Company-operations migrations: auditions onward.

Each migration is append-only and applied atomically by
the store; numbers continue from the technical era.
"""

from __future__ import annotations

MIGRATION_33: tuple[str, ...] = (
    """
    CREATE TABLE audition_sessions (
        id INTEGER PRIMARY KEY,
        production_id INTEGER NOT NULL REFERENCES productions (id),
        role_id INTEGER REFERENCES roles (id),
        session_on TEXT NOT NULL,
        starts_at TEXT NOT NULL, ends_at TEXT NOT NULL,
        venue TEXT NOT NULL DEFAULT '',
        panel TEXT NOT NULL DEFAULT '',
        capacity INTEGER NOT NULL DEFAULT 12,
        status TEXT NOT NULL DEFAULT 'scheduled',
        notes TEXT NOT NULL DEFAULT '',
        created_at TEXT NOT NULL, updated_at TEXT NOT NULL
    )""",
    """
    CREATE TABLE auditionees (
        id INTEGER PRIMARY KEY,
        session_id INTEGER NOT NULL REFERENCES audition_sessions (id),
        person_id INTEGER REFERENCES people (id),
        name TEXT NOT NULL, email TEXT NOT NULL DEFAULT '',
        slot_at TEXT NOT NULL DEFAULT '',
        status TEXT NOT NULL DEFAULT 'booked',
        score INTEGER, decision TEXT NOT NULL DEFAULT 'pending',
        notes TEXT NOT NULL DEFAULT '',
        created_at TEXT NOT NULL, updated_at TEXT NOT NULL
    )""",
    "CREATE INDEX auditionee_session_idx ON auditionees (session_id, status)",
)
