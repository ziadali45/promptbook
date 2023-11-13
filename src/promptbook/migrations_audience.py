"""Schema migrations 26-28: audience and front of house."""

from __future__ import annotations

MIGRATION_26: tuple[str, ...] = (
    """
    CREATE TABLE patrons (
        id INTEGER PRIMARY KEY,
        code TEXT NOT NULL UNIQUE, name TEXT NOT NULL,
        email TEXT NOT NULL DEFAULT '', phone TEXT NOT NULL DEFAULT '',
        kind TEXT NOT NULL DEFAULT 'individual',
        consent_email INTEGER NOT NULL DEFAULT 0,
        consent_post INTEGER NOT NULL DEFAULT 0,
        active INTEGER NOT NULL DEFAULT 1,
        notes TEXT NOT NULL DEFAULT '',
        created_at TEXT NOT NULL, updated_at TEXT NOT NULL
    )
    """,
    """
    CREATE TABLE memberships (
        id INTEGER PRIMARY KEY,
        patron_id INTEGER NOT NULL REFERENCES patrons (id),
        tier TEXT NOT NULL DEFAULT 'friend',
        starts_on TEXT NOT NULL, ends_on TEXT NOT NULL,
        fee_cents INTEGER NOT NULL DEFAULT 0,
        status TEXT NOT NULL DEFAULT 'active',
        notes TEXT NOT NULL DEFAULT '',
        created_at TEXT NOT NULL, updated_at TEXT NOT NULL
    )
    """,
    """
    CREATE TABLE group_bookings (
        id INTEGER PRIMARY KEY,
        performance_id INTEGER NOT NULL REFERENCES performances (id),
        patron_id INTEGER REFERENCES patrons (id),
        organiser TEXT NOT NULL, seats INTEGER NOT NULL DEFAULT 0,
        deposit_cents INTEGER NOT NULL DEFAULT 0,
        status TEXT NOT NULL DEFAULT 'held',
        notes TEXT NOT NULL DEFAULT '',
        created_at TEXT NOT NULL, updated_at TEXT NOT NULL
    )
    """,
    """
    CREATE TABLE access_bookings (
        id INTEGER PRIMARY KEY,
        performance_id INTEGER NOT NULL REFERENCES performances (id),
        patron_id INTEGER REFERENCES patrons (id),
        kind TEXT NOT NULL, seats INTEGER NOT NULL DEFAULT 1,
        companion_seats INTEGER NOT NULL DEFAULT 0,
        status TEXT NOT NULL DEFAULT 'requested',
        notes TEXT NOT NULL DEFAULT '',
        created_at TEXT NOT NULL, updated_at TEXT NOT NULL
    )
    """,
    "CREATE INDEX membership_idx ON memberships (patron_id, status)",
    "CREATE INDEX group_booking_idx ON group_bookings (performance_id, status)",
)

MIGRATION_27: tuple[str, ...] = (
    """
    CREATE TABLE surveys (
        id INTEGER PRIMARY KEY,
        production_id INTEGER NOT NULL REFERENCES productions (id),
        patron_id INTEGER REFERENCES patrons (id),
        submitted_on TEXT NOT NULL, rating INTEGER NOT NULL DEFAULT 0,
        recommend INTEGER NOT NULL DEFAULT 0,
        comments TEXT NOT NULL DEFAULT '',
        created_at TEXT NOT NULL, updated_at TEXT NOT NULL
    )
    """,
    """
    CREATE TABLE mailing_lists (
        id INTEGER PRIMARY KEY,
        code TEXT NOT NULL UNIQUE, name TEXT NOT NULL,
        description TEXT NOT NULL DEFAULT '',
        active INTEGER NOT NULL DEFAULT 1,
        notes TEXT NOT NULL DEFAULT '',
        created_at TEXT NOT NULL, updated_at TEXT NOT NULL
    )
    """,
    """
    CREATE TABLE list_subscriptions (
        id INTEGER PRIMARY KEY,
        list_id INTEGER NOT NULL REFERENCES mailing_lists (id),
        patron_id INTEGER NOT NULL REFERENCES patrons (id),
        status TEXT NOT NULL DEFAULT 'subscribed',
        subscribed_on TEXT NOT NULL,
        notes TEXT NOT NULL DEFAULT '',
        created_at TEXT NOT NULL, updated_at TEXT NOT NULL
    )
    """,
    "CREATE INDEX survey_idx ON surveys (production_id, rating)",
    "CREATE INDEX subscription_idx ON list_subscriptions (list_id, status)",
)

MIGRATION_28: tuple[str, ...] = (
    """
    CREATE TABLE usher_shifts (
        id INTEGER PRIMARY KEY,
        performance_id INTEGER NOT NULL REFERENCES performances (id),
        person_id INTEGER NOT NULL REFERENCES people (id),
        role TEXT NOT NULL DEFAULT 'usher',
        starts_at TEXT NOT NULL, ends_at TEXT NOT NULL,
        status TEXT NOT NULL DEFAULT 'scheduled',
        notes TEXT NOT NULL DEFAULT '',
        created_at TEXT NOT NULL, updated_at TEXT NOT NULL
    )""",
    """
    CREATE TABLE house_incidents (
        id INTEGER PRIMARY KEY,
        performance_id INTEGER REFERENCES performances (id),
        reported_on TEXT NOT NULL, kind TEXT NOT NULL, severity TEXT NOT NULL DEFAULT 'minor',
        description TEXT NOT NULL, status TEXT NOT NULL DEFAULT 'open',
        notes TEXT NOT NULL DEFAULT '',
        created_at TEXT NOT NULL, updated_at TEXT NOT NULL
    )""",
    """
    CREATE TABLE lost_property (
        id INTEGER PRIMARY KEY,
        found_on TEXT NOT NULL, description TEXT NOT NULL,
        location TEXT NOT NULL DEFAULT '', status TEXT NOT NULL DEFAULT 'held',
        claimed_by TEXT NOT NULL DEFAULT '',
        notes TEXT NOT NULL DEFAULT '',
        created_at TEXT NOT NULL, updated_at TEXT NOT NULL
    )""",
    """
    CREATE TABLE merchandise (
        id INTEGER PRIMARY KEY,
        code TEXT NOT NULL UNIQUE, name TEXT NOT NULL,
        price_cents INTEGER NOT NULL DEFAULT 0, stock INTEGER NOT NULL DEFAULT 0,
        active INTEGER NOT NULL DEFAULT 1,
        notes TEXT NOT NULL DEFAULT '',
        created_at TEXT NOT NULL, updated_at TEXT NOT NULL
    )""",
    """
    CREATE TABLE merch_sales (
        id INTEGER PRIMARY KEY,
        merchandise_id INTEGER NOT NULL REFERENCES merchandise (id),
        performance_id INTEGER REFERENCES performances (id),
        sold_on TEXT NOT NULL, quantity INTEGER NOT NULL DEFAULT 1,
        unit_price_cents INTEGER NOT NULL DEFAULT 0, total_cents INTEGER NOT NULL DEFAULT 0,
        channel TEXT NOT NULL DEFAULT 'foyer',
        notes TEXT NOT NULL DEFAULT '',
        created_at TEXT NOT NULL, updated_at TEXT NOT NULL
    )""",
    "CREATE INDEX usher_idx ON usher_shifts (performance_id, person_id)",
    "CREATE INDEX merch_sale_idx ON merch_sales (merchandise_id, sold_on)",
)

