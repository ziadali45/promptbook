"""Season-depth migrations: wigs, musicians, and later families."""

from __future__ import annotations

MIGRATION_53: tuple[str, ...] = (
    """
    CREATE TABLE wig_stock (
        id INTEGER PRIMARY KEY,
        code TEXT NOT NULL UNIQUE,
        name TEXT NOT NULL,
        style TEXT NOT NULL DEFAULT '',
        colour TEXT NOT NULL DEFAULT '',
        length_cm INTEGER NOT NULL DEFAULT 0,
        maker TEXT NOT NULL DEFAULT '',
        location TEXT NOT NULL DEFAULT '',
        production_id INTEGER REFERENCES productions (id),
        acquired_on TEXT,
        cost_cents INTEGER NOT NULL DEFAULT 0,
        status TEXT NOT NULL DEFAULT 'in_stock',
        notes TEXT NOT NULL DEFAULT '',
        created_at TEXT NOT NULL, updated_at TEXT NOT NULL
    )""",
    """
    CREATE TABLE wig_fittings (
        id INTEGER PRIMARY KEY,
        wig_id INTEGER NOT NULL REFERENCES wig_stock (id),
        person_id INTEGER NOT NULL REFERENCES people (id),
        production_id INTEGER REFERENCES productions (id),
        fitting_on TEXT NOT NULL,
        head_circumference_mm INTEGER NOT NULL DEFAULT 0,
        fee_cents INTEGER NOT NULL DEFAULT 0,
        status TEXT NOT NULL DEFAULT 'scheduled',
        alteration_notes TEXT NOT NULL DEFAULT '',
        notes TEXT NOT NULL DEFAULT '',
        created_at TEXT NOT NULL, updated_at TEXT NOT NULL
    )""",
    "CREATE INDEX wig_fitting_idx ON wig_fittings (wig_id, status, fitting_on)",
)
