"""Append-only schema migrations, contiguous from 1."""

from __future__ import annotations

from promptbook.migrations_foundation import (
    MIGRATION_1,
    MIGRATION_2,
    MIGRATION_3,
    MIGRATION_4,
    MIGRATION_5,
)
from promptbook.migrations_production import (
    MIGRATION_6,
    MIGRATION_7,
    MIGRATION_8,
    MIGRATION_9,
    MIGRATION_10,
    MIGRATION_11,
    MIGRATION_12,
)
from promptbook.migrations_people_touring import (
    MIGRATION_13,
    MIGRATION_14,
    MIGRATION_15,
    MIGRATION_16,
    MIGRATION_17,
    MIGRATION_18,
)
from promptbook.migrations_finance import (
    MIGRATION_19,
    MIGRATION_20,
    MIGRATION_21,
    MIGRATION_22,
    MIGRATION_23,
    MIGRATION_24,
    MIGRATION_25,
)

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

MIGRATION_29: tuple[str, ...] = (
    """
    CREATE TABLE set_pieces (
        id INTEGER PRIMARY KEY,
        production_id INTEGER NOT NULL REFERENCES productions (id),
        code TEXT NOT NULL, name TEXT NOT NULL,
        status TEXT NOT NULL DEFAULT 'planned',
        location TEXT NOT NULL DEFAULT '',
        notes TEXT NOT NULL DEFAULT '',
        created_at TEXT NOT NULL, updated_at TEXT NOT NULL
    )""",
    """
    CREATE TABLE cues (
        id INTEGER PRIMARY KEY,
        production_id INTEGER NOT NULL REFERENCES productions (id),
        kind TEXT NOT NULL, number TEXT NOT NULL,
        description TEXT NOT NULL DEFAULT '',
        standby_at TEXT NOT NULL DEFAULT '',
        status TEXT NOT NULL DEFAULT 'draft',
        notes TEXT NOT NULL DEFAULT '',
        created_at TEXT NOT NULL, updated_at TEXT NOT NULL
    )""",
    """
    CREATE TABLE show_reports (
        id INTEGER PRIMARY KEY,
        performance_id INTEGER NOT NULL REFERENCES performances (id),
        reported_by TEXT NOT NULL, house_count INTEGER NOT NULL DEFAULT 0,
        started_at TEXT NOT NULL DEFAULT '', ended_at TEXT NOT NULL DEFAULT '',
        status TEXT NOT NULL DEFAULT 'draft',
        notes TEXT NOT NULL DEFAULT '',
        created_at TEXT NOT NULL, updated_at TEXT NOT NULL
    )""",
    """
    CREATE TABLE equipment (
        id INTEGER PRIMARY KEY,
        code TEXT NOT NULL UNIQUE, name TEXT NOT NULL,
        category TEXT NOT NULL DEFAULT 'other',
        condition TEXT NOT NULL DEFAULT 'good',
        location TEXT NOT NULL DEFAULT '',
        active INTEGER NOT NULL DEFAULT 1,
        notes TEXT NOT NULL DEFAULT '',
        created_at TEXT NOT NULL, updated_at TEXT NOT NULL
    )""",
    "CREATE INDEX cue_idx ON cues (production_id, kind, number)",
)

MIGRATION_30: tuple[str, ...] = (
    """
    CREATE TABLE safety_checks (
        id INTEGER PRIMARY KEY,
        equipment_id INTEGER NOT NULL REFERENCES equipment (id),
        checked_on TEXT NOT NULL, result TEXT NOT NULL,
        next_due_on TEXT, checked_by TEXT NOT NULL DEFAULT '',
        notes TEXT NOT NULL DEFAULT '',
        created_at TEXT NOT NULL, updated_at TEXT NOT NULL
    )""",
    """
    CREATE TABLE consumables (
        id INTEGER PRIMARY KEY,
        code TEXT NOT NULL UNIQUE, name TEXT NOT NULL,
        stock INTEGER NOT NULL DEFAULT 0,
        reorder_level INTEGER NOT NULL DEFAULT 0,
        active INTEGER NOT NULL DEFAULT 1,
        notes TEXT NOT NULL DEFAULT '',
        created_at TEXT NOT NULL, updated_at TEXT NOT NULL
    )""",
    """
    CREATE TABLE risk_assessments (
        id INTEGER PRIMARY KEY,
        production_id INTEGER REFERENCES productions (id),
        activity TEXT NOT NULL, hazard TEXT NOT NULL,
        likelihood INTEGER NOT NULL DEFAULT 1, impact INTEGER NOT NULL DEFAULT 1,
        controls TEXT NOT NULL DEFAULT '',
        status TEXT NOT NULL DEFAULT 'draft', assessed_on TEXT NOT NULL,
        notes TEXT NOT NULL DEFAULT '',
        created_at TEXT NOT NULL, updated_at TEXT NOT NULL
    )""",
    "CREATE INDEX safety_idx ON safety_checks (equipment_id, checked_on)",
)

MIGRATION_31: tuple[str, ...] = (
    """
    CREATE TABLE campaigns (
        id INTEGER PRIMARY KEY,
        production_id INTEGER REFERENCES productions (id),
        code TEXT NOT NULL UNIQUE, name TEXT NOT NULL,
        status TEXT NOT NULL DEFAULT 'planned',
        starts_on TEXT NOT NULL, ends_on TEXT NOT NULL,
        budget_cents INTEGER NOT NULL DEFAULT 0,
        notes TEXT NOT NULL DEFAULT '',
        created_at TEXT NOT NULL, updated_at TEXT NOT NULL
    )""",
    """
    CREATE TABLE campaign_spend (
        id INTEGER PRIMARY KEY,
        campaign_id INTEGER NOT NULL REFERENCES campaigns (id),
        channel TEXT NOT NULL, spent_on TEXT NOT NULL,
        amount_cents INTEGER NOT NULL,
        attributed_cents INTEGER NOT NULL DEFAULT 0,
        notes TEXT NOT NULL DEFAULT '',
        created_at TEXT NOT NULL, updated_at TEXT NOT NULL
    )""",
    """
    CREATE TABLE press_invitations (
        id INTEGER PRIMARY KEY,
        performance_id INTEGER NOT NULL REFERENCES performances (id),
        outlet TEXT NOT NULL, reviewer TEXT NOT NULL DEFAULT '',
        seats INTEGER NOT NULL DEFAULT 2,
        status TEXT NOT NULL DEFAULT 'invited',
        quote TEXT NOT NULL DEFAULT '',
        notes TEXT NOT NULL DEFAULT '',
        created_at TEXT NOT NULL, updated_at TEXT NOT NULL
    )""",
    """
    CREATE TABLE assets (
        id INTEGER PRIMARY KEY,
        production_id INTEGER REFERENCES productions (id),
        code TEXT NOT NULL UNIQUE, kind TEXT NOT NULL,
        title TEXT NOT NULL, status TEXT NOT NULL DEFAULT 'draft',
        approved_by TEXT NOT NULL DEFAULT '',
        notes TEXT NOT NULL DEFAULT '',
        created_at TEXT NOT NULL, updated_at TEXT NOT NULL
    )""",
)

MIGRATION_32: tuple[str, ...] = (
    """
    CREATE TABLE actor_roles (
        id INTEGER PRIMARY KEY,
        actor TEXT NOT NULL, role TEXT NOT NULL,
        granted_by TEXT NOT NULL,
        active INTEGER NOT NULL DEFAULT 1,
        notes TEXT NOT NULL DEFAULT '',
        created_at TEXT NOT NULL, updated_at TEXT NOT NULL,
        UNIQUE (actor, role)
    )""",
    "CREATE INDEX actor_role_idx ON actor_roles (actor, active)",
)

MIGRATIONS: tuple[tuple[int, str, tuple[str, ...]], ...] = (
    (1, "audit productions people rehearsals", MIGRATION_1),
    (2, "roles and castings", MIGRATION_2),
    (3, "venues bookings blackouts", MIGRATION_3),
    (4, "props costumes fittings", MIGRATION_4),
    (5, "performances ticketing sales", MIGRATION_5),
    (6, "rehearsal calls", MIGRATION_6),
    (7, "scenes", MIGRATION_7),
    (8, "action items", MIGRATION_8),
    (9, "budget lines", MIGRATION_9),
    (10, "milestones readiness", MIGRATION_10),
    (11, "risks decisions", MIGRATION_11),
    (12, "assignments rights", MIGRATION_12),
    (13, "availability skills", MIGRATION_13),
    (14, "emergency training", MIGRATION_14),
    (15, "contracts", MIGRATION_15),
    (16, "tours stops", MIGRATION_16),
    (17, "travel lodging", MIGRATION_17),
    (18, "per diems freight", MIGRATION_18),
    (19, "accounts", MIGRATION_19),
    (20, "journals", MIGRATION_20),
    (21, "invoices bills", MIGRATION_21),
    (22, "payments", MIGRATION_22),
    (23, "grants", MIGRATION_23),
    (24, "donors donations", MIGRATION_24),
    (25, "bank reconciliation", MIGRATION_25),
    (26, "patrons memberships group access", MIGRATION_26),
    (27, "surveys mailing lists", MIGRATION_27),
    (28, "front of house", MIGRATION_28),
    (29, "set pieces cues show reports equipment", MIGRATION_29),
    (30, "safety consumables risk assessments", MIGRATION_30),
    (31, "campaigns press assets", MIGRATION_31),
    (32, "actor roles", MIGRATION_32),
)
