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


MIGRATION_54: tuple[str, ...] = (
    """
    CREATE TABLE musician_engagements (
        id INTEGER PRIMARY KEY,
        code TEXT NOT NULL UNIQUE,
        person_id INTEGER NOT NULL REFERENCES people (id),
        production_id INTEGER NOT NULL
            REFERENCES productions (id),
        instrument TEXT NOT NULL,
        chair_number INTEGER NOT NULL DEFAULT 1,
        fee_cents INTEGER NOT NULL DEFAULT 0,
        paid_cents INTEGER NOT NULL DEFAULT 0,
        starts_on TEXT NOT NULL,
        ends_on TEXT NOT NULL,
        status TEXT NOT NULL DEFAULT 'offered',
        notes TEXT NOT NULL DEFAULT '',
        created_at TEXT NOT NULL, updated_at TEXT NOT NULL
    )""",
    """
    CREATE TABLE musician_calls (
        id INTEGER PRIMARY KEY,
        engagement_id INTEGER NOT NULL
            REFERENCES musician_engagements (id),
        performance_id INTEGER REFERENCES performances (id),
        call_on TEXT NOT NULL,
        fee_cents INTEGER NOT NULL DEFAULT 0,
        doubling_instrument TEXT NOT NULL DEFAULT '',
        status TEXT NOT NULL DEFAULT 'scheduled',
        notes TEXT NOT NULL DEFAULT '',
        created_at TEXT NOT NULL, updated_at TEXT NOT NULL
    )""",
    "CREATE INDEX musician_call_idx ON musician_calls (engagement_id, status, call_on)",
)


MIGRATION_55: tuple[str, ...] = (
    """
    CREATE TABLE special_effects (
        id INTEGER PRIMARY KEY,
        code TEXT NOT NULL UNIQUE,
        name TEXT NOT NULL,
        kind TEXT NOT NULL DEFAULT 'pyro',
        production_id INTEGER REFERENCES productions (id),
        operator_name TEXT NOT NULL DEFAULT '',
        licence_expires_on TEXT,
        unit_cost_cents INTEGER NOT NULL DEFAULT 0,
        fired_count INTEGER NOT NULL DEFAULT 0,
        spent_cents INTEGER NOT NULL DEFAULT 0,
        status TEXT NOT NULL DEFAULT 'planned',
        notes TEXT NOT NULL DEFAULT '',
        created_at TEXT NOT NULL, updated_at TEXT NOT NULL
    )""",
    """
    CREATE TABLE effect_checks (
        id INTEGER PRIMARY KEY,
        effect_id INTEGER NOT NULL
            REFERENCES special_effects (id),
        checked_on TEXT NOT NULL,
        checker TEXT NOT NULL,
        result TEXT NOT NULL DEFAULT 'pending',
        exclusion_metres INTEGER NOT NULL DEFAULT 0,
        status TEXT NOT NULL DEFAULT 'scheduled',
        notes TEXT NOT NULL DEFAULT '',
        created_at TEXT NOT NULL, updated_at TEXT NOT NULL
    )""",
    "CREATE INDEX effect_check_idx ON effect_checks (effect_id, status, checked_on)",
)


MIGRATION_56: tuple[str, ...] = (
    """
    CREATE TABLE rigging_systems (
        id INTEGER PRIMARY KEY,
        code TEXT NOT NULL UNIQUE,
        name TEXT NOT NULL,
        venue_id INTEGER REFERENCES venues (id),
        production_id INTEGER REFERENCES productions (id),
        load_capacity_kg INTEGER NOT NULL DEFAULT 0,
        installed_on TEXT,
        last_inspection_on TEXT,
        next_inspection_on TEXT,
        status TEXT NOT NULL DEFAULT 'in_service',
        notes TEXT NOT NULL DEFAULT '',
        created_at TEXT NOT NULL, updated_at TEXT NOT NULL
    )""",
    """
    CREATE TABLE rigging_inspections (
        id INTEGER PRIMARY KEY,
        system_id INTEGER NOT NULL
            REFERENCES rigging_systems (id),
        inspected_on TEXT NOT NULL,
        inspector TEXT NOT NULL,
        load_tested_kg INTEGER NOT NULL DEFAULT 0,
        result TEXT NOT NULL DEFAULT 'pending',
        next_due_on TEXT,
        status TEXT NOT NULL DEFAULT 'scheduled',
        notes TEXT NOT NULL DEFAULT '',
        created_at TEXT NOT NULL, updated_at TEXT NOT NULL
    )""",
    "CREATE INDEX rigging_inspection_idx ON rigging_inspections (system_id, status)",
)


MIGRATION_57: tuple[str, ...] = (
    """
    CREATE TABLE surtitle_scripts (
        id INTEGER PRIMARY KEY,
        code TEXT NOT NULL UNIQUE,
        production_id INTEGER NOT NULL
            REFERENCES productions (id),
        language TEXT NOT NULL,
        title TEXT NOT NULL,
        translator TEXT NOT NULL DEFAULT '',
        cue_count INTEGER NOT NULL DEFAULT 0,
        status TEXT NOT NULL DEFAULT 'draft',
        notes TEXT NOT NULL DEFAULT '',
        created_at TEXT NOT NULL, updated_at TEXT NOT NULL
    )""",
    """
    CREATE TABLE surtitle_cues (
        id INTEGER PRIMARY KEY,
        script_id INTEGER NOT NULL
            REFERENCES surtitle_scripts (id),
        cue_number INTEGER NOT NULL,
        starts_at TEXT NOT NULL DEFAULT '',
        speaker TEXT NOT NULL DEFAULT '',
        line_text TEXT NOT NULL,
        status TEXT NOT NULL DEFAULT 'draft',
        notes TEXT NOT NULL DEFAULT '',
        created_at TEXT NOT NULL, updated_at TEXT NOT NULL
    )""",
    "CREATE INDEX surtitle_cue_idx ON surtitle_cues (script_id, cue_number)",
)


MIGRATION_58: tuple[str, ...] = (
    """
    CREATE TABLE legacy_pledges (
        id INTEGER PRIMARY KEY,
        code TEXT NOT NULL UNIQUE,
        donor_name TEXT NOT NULL,
        estimated_cents INTEGER NOT NULL DEFAULT 0,
        received_cents INTEGER NOT NULL DEFAULT 0,
        solicitor TEXT NOT NULL DEFAULT '',
        pledged_on TEXT,
        status TEXT NOT NULL DEFAULT 'pledged',
        notes TEXT NOT NULL DEFAULT '',
        created_at TEXT NOT NULL, updated_at TEXT NOT NULL
    )""",
    """
    CREATE TABLE legacy_receipts (
        id INTEGER PRIMARY KEY,
        pledge_id INTEGER NOT NULL
            REFERENCES legacy_pledges (id),
        received_on TEXT NOT NULL,
        amount_cents INTEGER NOT NULL DEFAULT 0,
        estate_reference TEXT NOT NULL DEFAULT '',
        status TEXT NOT NULL DEFAULT 'received',
        notes TEXT NOT NULL DEFAULT '',
        created_at TEXT NOT NULL, updated_at TEXT NOT NULL
    )""",
    "CREATE INDEX legacy_receipt_idx ON legacy_receipts (pledge_id, received_on)",
)


MIGRATION_59: tuple[str, ...] = (
    """
    CREATE TABLE coproduction_agreements (
        id INTEGER PRIMARY KEY,
        code TEXT NOT NULL UNIQUE,
        production_id INTEGER NOT NULL
            REFERENCES productions (id),
        partner TEXT NOT NULL,
        share_bp INTEGER NOT NULL DEFAULT 0,
        guarantee_cents INTEGER NOT NULL DEFAULT 0,
        recouped_cents INTEGER NOT NULL DEFAULT 0,
        signed_on TEXT,
        status TEXT NOT NULL DEFAULT 'negotiating',
        notes TEXT NOT NULL DEFAULT '',
        created_at TEXT NOT NULL, updated_at TEXT NOT NULL
    )""",
    """
    CREATE TABLE coproduction_settlements (
        id INTEGER PRIMARY KEY,
        agreement_id INTEGER NOT NULL
            REFERENCES coproduction_agreements (id),
        settled_on TEXT NOT NULL,
        gross_cents INTEGER NOT NULL DEFAULT 0,
        partner_share_cents INTEGER NOT NULL DEFAULT 0,
        status TEXT NOT NULL DEFAULT 'recorded',
        notes TEXT NOT NULL DEFAULT '',
        created_at TEXT NOT NULL, updated_at TEXT NOT NULL
    )""",
    "CREATE INDEX coproduction_settlement_idx"
    " ON coproduction_settlements (agreement_id, settled_on)",
)


MIGRATION_60: tuple[str, ...] = (
    """
    CREATE TABLE volunteers (
        id INTEGER PRIMARY KEY,
        code TEXT NOT NULL UNIQUE,
        name TEXT NOT NULL,
        email TEXT NOT NULL DEFAULT '',
        skills TEXT NOT NULL DEFAULT '',
        joined_on TEXT,
        status TEXT NOT NULL DEFAULT 'applied',
        notes TEXT NOT NULL DEFAULT '',
        created_at TEXT NOT NULL, updated_at TEXT NOT NULL
    )""",
    """
    CREATE TABLE volunteer_shifts (
        id INTEGER PRIMARY KEY,
        volunteer_id INTEGER NOT NULL
            REFERENCES volunteers (id),
        production_id INTEGER REFERENCES productions (id),
        shift_on TEXT NOT NULL,
        role TEXT NOT NULL DEFAULT '',
        minutes INTEGER NOT NULL DEFAULT 0,
        status TEXT NOT NULL DEFAULT 'scheduled',
        notes TEXT NOT NULL DEFAULT '',
        created_at TEXT NOT NULL, updated_at TEXT NOT NULL
    )""",
    "CREATE INDEX volunteer_shift_idx ON volunteer_shifts (volunteer_id, status, shift_on)",
)
