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
from promptbook.migrations_audience import MIGRATION_26, MIGRATION_27, MIGRATION_28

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
