"""Schema migrations 13-18: people depth and touring."""

from __future__ import annotations

MIGRATION_13 = (
    """
    CREATE TABLE availability (
        id INTEGER PRIMARY KEY,
        person_id INTEGER NOT NULL REFERENCES people (id),
        kind TEXT NOT NULL DEFAULT 'unavailable',
        starts_on TEXT NOT NULL, ends_on TEXT NOT NULL,
        notes TEXT NOT NULL DEFAULT '',
        created_at TEXT NOT NULL, updated_at TEXT NOT NULL
    )
    """,
    """
    CREATE TABLE person_skills (
        id INTEGER PRIMARY KEY,
        person_id INTEGER NOT NULL REFERENCES people (id),
        skill TEXT NOT NULL,
        level TEXT NOT NULL DEFAULT 'competent',
        notes TEXT NOT NULL DEFAULT '',
        created_at TEXT NOT NULL, updated_at TEXT NOT NULL,
        UNIQUE (person_id, skill)
    )
    """,
    "CREATE INDEX availability_idx ON availability (person_id, starts_on)",
    "CREATE INDEX skill_idx ON person_skills (skill, level)",
)

MIGRATION_14 = (
    """
    CREATE TABLE emergency_contacts (
        id INTEGER PRIMARY KEY,
        person_id INTEGER NOT NULL REFERENCES people (id),
        name TEXT NOT NULL,
        relationship TEXT NOT NULL DEFAULT '',
        phone TEXT NOT NULL,
        is_primary INTEGER NOT NULL DEFAULT 0,
        notes TEXT NOT NULL DEFAULT '',
        created_at TEXT NOT NULL, updated_at TEXT NOT NULL
    )
    """,
    """
    CREATE TABLE training_records (
        id INTEGER PRIMARY KEY,
        person_id INTEGER NOT NULL REFERENCES people (id),
        course TEXT NOT NULL,
        provider TEXT NOT NULL DEFAULT '',
        completed_on TEXT NOT NULL,
        expires_on TEXT,
        notes TEXT NOT NULL DEFAULT '',
        created_at TEXT NOT NULL, updated_at TEXT NOT NULL
    )
    """,
    "CREATE INDEX emergency_idx ON emergency_contacts (person_id, is_primary)",
    "CREATE INDEX training_idx ON training_records (person_id, expires_on)",
)

MIGRATION_15 = (
    """
    CREATE TABLE contracts (
        id INTEGER PRIMARY KEY,
        person_id INTEGER NOT NULL REFERENCES people (id),
        production_id INTEGER REFERENCES productions (id),
        kind TEXT NOT NULL DEFAULT 'session',
        starts_on TEXT, ends_on TEXT,
        fee_cents INTEGER,
        payment_terms TEXT NOT NULL DEFAULT '',
        status TEXT NOT NULL DEFAULT 'draft',
        notes TEXT NOT NULL DEFAULT '',
        created_at TEXT NOT NULL, updated_at TEXT NOT NULL
    )
    """,
    "CREATE INDEX contract_idx ON contracts (person_id, status)",
    "CREATE INDEX contract_prod_idx ON contracts (production_id, status)",
)

MIGRATION_16 = (
    """
    CREATE TABLE tours (
        id INTEGER PRIMARY KEY,
        production_id INTEGER NOT NULL
            REFERENCES productions (id),
        code TEXT NOT NULL UNIQUE,
        name TEXT NOT NULL,
        starts_on TEXT, ends_on TEXT,
        status TEXT NOT NULL DEFAULT 'planning',
        notes TEXT NOT NULL DEFAULT '',
        active INTEGER NOT NULL DEFAULT 1,
        created_at TEXT NOT NULL, updated_at TEXT NOT NULL
    )
    """,
    """
    CREATE TABLE tour_stops (
        id INTEGER PRIMARY KEY,
        tour_id INTEGER NOT NULL REFERENCES tours (id),
        venue_id INTEGER REFERENCES venues (id),
        city TEXT NOT NULL DEFAULT '',
        arrives_on TEXT NOT NULL, departs_on TEXT NOT NULL,
        guarantee_cents INTEGER,
        split_bp INTEGER NOT NULL DEFAULT 0,
        box_office_cents INTEGER,
        status TEXT NOT NULL DEFAULT 'planned',
        notes TEXT NOT NULL DEFAULT '',
        created_at TEXT NOT NULL, updated_at TEXT NOT NULL
    )
    """,
    "CREATE INDEX tour_idx ON tours (production_id, status)",
    "CREATE INDEX stop_idx ON tour_stops (tour_id, arrives_on)",
)

MIGRATION_17 = (
    """
    CREATE TABLE travel_legs (
        id INTEGER PRIMARY KEY,
        tour_id INTEGER NOT NULL REFERENCES tours (id),
        from_place TEXT NOT NULL, to_place TEXT NOT NULL,
        mode TEXT NOT NULL DEFAULT 'coach',
        departs_on TEXT NOT NULL, departs_at TEXT,
        arrives_on TEXT, arrives_at TEXT,
        passengers INTEGER NOT NULL DEFAULT 1,
        cost_cents INTEGER,
        status TEXT NOT NULL DEFAULT 'planned',
        notes TEXT NOT NULL DEFAULT '',
        created_at TEXT NOT NULL, updated_at TEXT NOT NULL
    )
    """,
    """
    CREATE TABLE accommodation (
        id INTEGER PRIMARY KEY,
        tour_stop_id INTEGER NOT NULL
            REFERENCES tour_stops (id),
        property TEXT NOT NULL,
        rooms INTEGER NOT NULL DEFAULT 1,
        checkin_on TEXT NOT NULL, checkout_on TEXT NOT NULL,
        rate_cents INTEGER,
        status TEXT NOT NULL DEFAULT 'reserved',
        notes TEXT NOT NULL DEFAULT '',
        created_at TEXT NOT NULL, updated_at TEXT NOT NULL
    )
    """,
    "CREATE INDEX travel_idx ON travel_legs (tour_id, departs_on)",
    "CREATE INDEX lodging_idx ON accommodation (tour_stop_id, checkin_on)",
)

MIGRATION_18 = (
    """
    CREATE TABLE per_diems (
        id INTEGER PRIMARY KEY,
        tour_id INTEGER NOT NULL REFERENCES tours (id),
        person_id INTEGER NOT NULL REFERENCES people (id),
        starts_on TEXT NOT NULL, ends_on TEXT NOT NULL,
        rate_cents INTEGER NOT NULL DEFAULT 0,
        status TEXT NOT NULL DEFAULT 'accrued',
        notes TEXT NOT NULL DEFAULT '',
        created_at TEXT NOT NULL, updated_at TEXT NOT NULL
    )
    """,
    """
    CREATE TABLE freight (
        id INTEGER PRIMARY KEY,
        tour_id INTEGER NOT NULL REFERENCES tours (id),
        description TEXT NOT NULL,
        carrier TEXT NOT NULL DEFAULT '',
        weight_kg INTEGER,
        cost_cents INTEGER,
        status TEXT NOT NULL DEFAULT 'booked',
        notes TEXT NOT NULL DEFAULT '',
        created_at TEXT NOT NULL, updated_at TEXT NOT NULL
    )
    """,
    "CREATE INDEX per_diem_idx ON per_diems (tour_id, person_id)",
    "CREATE INDEX freight_idx ON freight (tour_id, status)",
)

