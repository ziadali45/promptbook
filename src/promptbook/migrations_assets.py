"""Asset-era migrations: storage, keys, sponsors, vehicles, media."""

from __future__ import annotations

MIGRATION_39: tuple[str, ...] = (
    """
    CREATE TABLE storage_units (
        id INTEGER PRIMARY KEY,
        code TEXT NOT NULL UNIQUE,
        name TEXT NOT NULL, location TEXT NOT NULL DEFAULT '',
        capacity_items INTEGER NOT NULL DEFAULT 100,
        monthly_cost_cents INTEGER NOT NULL DEFAULT 0,
        active INTEGER NOT NULL DEFAULT 1,
        notes TEXT NOT NULL DEFAULT '',
        created_at TEXT NOT NULL, updated_at TEXT NOT NULL
    )""",
    """
    CREATE TABLE stored_items (
        id INTEGER PRIMARY KEY,
        unit_id INTEGER NOT NULL REFERENCES storage_units (id),
        production_id INTEGER REFERENCES productions (id),
        label TEXT NOT NULL, quantity INTEGER NOT NULL DEFAULT 1,
        stored_on TEXT NOT NULL, removed_on TEXT,
        status TEXT NOT NULL DEFAULT 'stored',
        notes TEXT NOT NULL DEFAULT '',
        created_at TEXT NOT NULL, updated_at TEXT NOT NULL
    )""",
    "CREATE INDEX stored_unit_idx ON stored_items (unit_id, status)",
)


MIGRATION_40: tuple[str, ...] = (
    """
    CREATE TABLE access_keys (
        id INTEGER PRIMARY KEY,
        code TEXT NOT NULL UNIQUE,
        label TEXT NOT NULL, venue TEXT NOT NULL DEFAULT '',
        copies INTEGER NOT NULL DEFAULT 1,
        active INTEGER NOT NULL DEFAULT 1,
        notes TEXT NOT NULL DEFAULT '',
        created_at TEXT NOT NULL, updated_at TEXT NOT NULL
    )""",
    """
    CREATE TABLE key_loans (
        id INTEGER PRIMARY KEY,
        key_id INTEGER NOT NULL REFERENCES access_keys (id),
        person_id INTEGER REFERENCES people (id),
        holder TEXT NOT NULL,
        issued_on TEXT NOT NULL, due_on TEXT,
        returned_on TEXT,
        status TEXT NOT NULL DEFAULT 'out',
        notes TEXT NOT NULL DEFAULT '',
        created_at TEXT NOT NULL, updated_at TEXT NOT NULL
    )""",
    "CREATE INDEX loan_key_idx ON key_loans (key_id, status)",
)


MIGRATION_41: tuple[str, ...] = (
    """
    CREATE TABLE sponsors (
        id INTEGER PRIMARY KEY,
        code TEXT NOT NULL UNIQUE,
        name TEXT NOT NULL, contact TEXT NOT NULL DEFAULT '',
        tier TEXT NOT NULL DEFAULT 'supporter',
        pledged_cents INTEGER NOT NULL DEFAULT 0,
        received_cents INTEGER NOT NULL DEFAULT 0,
        starts_on TEXT, ends_on TEXT,
        status TEXT NOT NULL DEFAULT 'prospect',
        notes TEXT NOT NULL DEFAULT '',
        created_at TEXT NOT NULL, updated_at TEXT NOT NULL
    )""",
    """
    CREATE TABLE sponsor_benefits (
        id INTEGER PRIMARY KEY,
        sponsor_id INTEGER NOT NULL REFERENCES sponsors (id),
        production_id INTEGER REFERENCES productions (id),
        benefit TEXT NOT NULL, due_on TEXT,
        delivered_on TEXT,
        status TEXT NOT NULL DEFAULT 'promised',
        notes TEXT NOT NULL DEFAULT '',
        created_at TEXT NOT NULL, updated_at TEXT NOT NULL
    )""",
    "CREATE INDEX benefit_sponsor_idx ON sponsor_benefits (sponsor_id, status)",
)



MIGRATION_42: tuple[str, ...] = (
    """
    CREATE TABLE vehicles (
        id INTEGER PRIMARY KEY,
        code TEXT NOT NULL UNIQUE,
        label TEXT NOT NULL, kind TEXT NOT NULL DEFAULT 'van',
        seats INTEGER NOT NULL DEFAULT 0,
        load_kg INTEGER NOT NULL DEFAULT 0,
        registration TEXT NOT NULL DEFAULT '',
        insured_until TEXT, inspected_until TEXT,
        active INTEGER NOT NULL DEFAULT 1,
        notes TEXT NOT NULL DEFAULT '',
        created_at TEXT NOT NULL, updated_at TEXT NOT NULL
    )""",
    """
    CREATE TABLE vehicle_bookings (
        id INTEGER PRIMARY KEY,
        vehicle_id INTEGER NOT NULL REFERENCES vehicles (id),
        production_id INTEGER REFERENCES productions (id),
        driver TEXT NOT NULL DEFAULT '',
        starts_on TEXT NOT NULL, ends_on TEXT NOT NULL,
        purpose TEXT NOT NULL DEFAULT '',
        odometer_start INTEGER, odometer_end INTEGER,
        status TEXT NOT NULL DEFAULT 'booked',
        notes TEXT NOT NULL DEFAULT '',
        created_at TEXT NOT NULL, updated_at TEXT NOT NULL
    )""",
    "CREATE INDEX vehicle_booking_idx ON vehicle_bookings (vehicle_id, status)",
)



MIGRATION_43: tuple[str, ...] = (
    """
    CREATE TABLE media_assets (
        id INTEGER PRIMARY KEY,
        code TEXT NOT NULL UNIQUE,
        production_id INTEGER REFERENCES productions (id),
        kind TEXT NOT NULL DEFAULT 'photo',
        title TEXT NOT NULL,
        captured_on TEXT, creator TEXT NOT NULL DEFAULT '',
        rights_until TEXT, location TEXT NOT NULL DEFAULT '',
        status TEXT NOT NULL DEFAULT 'held',
        notes TEXT NOT NULL DEFAULT '',
        created_at TEXT NOT NULL, updated_at TEXT NOT NULL
    )""",
    """
    CREATE TABLE media_usages (
        id INTEGER PRIMARY KEY,
        asset_id INTEGER NOT NULL REFERENCES media_assets (id),
        channel TEXT NOT NULL, used_on TEXT NOT NULL,
        campaign TEXT NOT NULL DEFAULT '',
        notes TEXT NOT NULL DEFAULT '',
        created_at TEXT NOT NULL, updated_at TEXT NOT NULL
    )""",
    "CREATE INDEX media_usage_idx ON media_usages (asset_id, used_on)",
)
