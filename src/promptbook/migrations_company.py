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


MIGRATION_34: tuple[str, ...] = (
    """
    CREATE TABLE payroll_runs (
        id INTEGER PRIMARY KEY,
        code TEXT NOT NULL UNIQUE,
        period_start TEXT NOT NULL, period_end TEXT NOT NULL,
        status TEXT NOT NULL DEFAULT 'draft',
        notes TEXT NOT NULL DEFAULT '',
        created_at TEXT NOT NULL, updated_at TEXT NOT NULL
    )""",
    """
    CREATE TABLE payslip_lines (
        id INTEGER PRIMARY KEY,
        run_id INTEGER NOT NULL REFERENCES payroll_runs (id),
        person_id INTEGER NOT NULL REFERENCES people (id),
        contract_id INTEGER REFERENCES contracts (id),
        gross_cents INTEGER NOT NULL DEFAULT 0,
        deductions_cents INTEGER NOT NULL DEFAULT 0,
        net_cents INTEGER NOT NULL DEFAULT 0,
        status TEXT NOT NULL DEFAULT 'pending',
        notes TEXT NOT NULL DEFAULT '',
        created_at TEXT NOT NULL, updated_at TEXT NOT NULL
    )""",
    "CREATE INDEX payslip_run_idx ON payslip_lines (run_id, status)",
)


MIGRATION_35: tuple[str, ...] = (
    """
    CREATE TABLE gift_vouchers (
        id INTEGER PRIMARY KEY,
        code TEXT NOT NULL UNIQUE,
        face_cents INTEGER NOT NULL DEFAULT 0,
        balance_cents INTEGER NOT NULL DEFAULT 0,
        purchaser TEXT NOT NULL DEFAULT '',
        issued_on TEXT NOT NULL, expires_on TEXT,
        status TEXT NOT NULL DEFAULT 'active',
        notes TEXT NOT NULL DEFAULT '',
        created_at TEXT NOT NULL, updated_at TEXT NOT NULL
    )""",
    """
    CREATE TABLE voucher_redemptions (
        id INTEGER PRIMARY KEY,
        voucher_id INTEGER NOT NULL REFERENCES gift_vouchers (id),
        performance_id INTEGER REFERENCES performances (id),
        redeemed_on TEXT NOT NULL,
        amount_cents INTEGER NOT NULL DEFAULT 0,
        notes TEXT NOT NULL DEFAULT '',
        created_at TEXT NOT NULL, updated_at TEXT NOT NULL
    )""",
    "CREATE INDEX redemption_voucher_idx ON voucher_redemptions (voucher_id)",
)


MIGRATION_36: tuple[str, ...] = (
    """
    CREATE TABLE insurance_policies (
        id INTEGER PRIMARY KEY,
        code TEXT NOT NULL UNIQUE,
        insurer TEXT NOT NULL, kind TEXT NOT NULL,
        cover_cents INTEGER NOT NULL DEFAULT 0,
        premium_cents INTEGER NOT NULL DEFAULT 0,
        starts_on TEXT NOT NULL, ends_on TEXT NOT NULL,
        status TEXT NOT NULL DEFAULT 'active',
        notes TEXT NOT NULL DEFAULT '',
        created_at TEXT NOT NULL, updated_at TEXT NOT NULL
    )""",
    """
    CREATE TABLE insurance_claims (
        id INTEGER PRIMARY KEY,
        policy_id INTEGER NOT NULL REFERENCES insurance_policies (id),
        production_id INTEGER REFERENCES productions (id),
        claimed_on TEXT NOT NULL, incident_on TEXT NOT NULL,
        amount_cents INTEGER NOT NULL DEFAULT 0,
        settled_cents INTEGER NOT NULL DEFAULT 0,
        status TEXT NOT NULL DEFAULT 'open',
        notes TEXT NOT NULL DEFAULT '',
        created_at TEXT NOT NULL, updated_at TEXT NOT NULL
    )""",
    "CREATE INDEX claim_policy_idx ON insurance_claims (policy_id, status)",
)


MIGRATION_37: tuple[str, ...] = (
    """
    CREATE TABLE script_submissions (
        id INTEGER PRIMARY KEY,
        code TEXT NOT NULL UNIQUE,
        title TEXT NOT NULL, writer TEXT NOT NULL,
        submitted_on TEXT NOT NULL,
        cast_size INTEGER, running_minutes INTEGER,
        status TEXT NOT NULL DEFAULT 'received',
        notes TEXT NOT NULL DEFAULT '',
        created_at TEXT NOT NULL, updated_at TEXT NOT NULL
    )""",
    """
    CREATE TABLE reader_reports (
        id INTEGER PRIMARY KEY,
        submission_id INTEGER NOT NULL REFERENCES script_submissions (id),
        reader TEXT NOT NULL, reported_on TEXT NOT NULL,
        score INTEGER, recommendation TEXT NOT NULL DEFAULT 'consider',
        summary TEXT NOT NULL DEFAULT '',
        notes TEXT NOT NULL DEFAULT '',
        created_at TEXT NOT NULL, updated_at TEXT NOT NULL
    )""",
    "CREATE INDEX report_submission_idx ON reader_reports (submission_id)",
)


MIGRATION_38: tuple[str, ...] = (
    """
    CREATE TABLE workshops (
        id INTEGER PRIMARY KEY,
        code TEXT NOT NULL UNIQUE,
        title TEXT NOT NULL, facilitator TEXT NOT NULL DEFAULT '',
        production_id INTEGER REFERENCES productions (id),
        session_on TEXT NOT NULL,
        starts_at TEXT NOT NULL, ends_at TEXT NOT NULL,
        capacity INTEGER NOT NULL DEFAULT 20,
        fee_cents INTEGER NOT NULL DEFAULT 0,
        status TEXT NOT NULL DEFAULT 'scheduled',
        notes TEXT NOT NULL DEFAULT '',
        created_at TEXT NOT NULL, updated_at TEXT NOT NULL
    )""",
    """
    CREATE TABLE workshop_enrolments (
        id INTEGER PRIMARY KEY,
        workshop_id INTEGER NOT NULL REFERENCES workshops (id),
        name TEXT NOT NULL, email TEXT NOT NULL DEFAULT '',
        places INTEGER NOT NULL DEFAULT 1,
        paid_cents INTEGER NOT NULL DEFAULT 0,
        status TEXT NOT NULL DEFAULT 'booked',
        notes TEXT NOT NULL DEFAULT '',
        created_at TEXT NOT NULL, updated_at TEXT NOT NULL
    )""",
    "CREATE INDEX enrolment_workshop_idx ON workshop_enrolments (workshop_id, status)",
)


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
