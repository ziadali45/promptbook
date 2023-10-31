"""Append-only schema migrations, contiguous from 1."""

from __future__ import annotations

MIGRATION_1 = (
    """
    CREATE TABLE audit_log (
        id INTEGER PRIMARY KEY, actor TEXT NOT NULL,
        action TEXT NOT NULL, entity TEXT NOT NULL,
        entity_id INTEGER, detail TEXT NOT NULL DEFAULT '',
        created_at TEXT NOT NULL
    )
    """,
    """
    CREATE TABLE productions (
        id INTEGER PRIMARY KEY, code TEXT NOT NULL UNIQUE,
        title TEXT NOT NULL, playwright TEXT NOT NULL DEFAULT '',
        status TEXT NOT NULL DEFAULT 'planned',
        opens_on TEXT, closes_on TEXT,
        notes TEXT NOT NULL DEFAULT '',
        active INTEGER NOT NULL DEFAULT 1,
        created_at TEXT NOT NULL, updated_at TEXT NOT NULL
    )
    """,
    """
    CREATE TABLE people (
        id INTEGER PRIMARY KEY, code TEXT NOT NULL UNIQUE,
        name TEXT NOT NULL, kind TEXT NOT NULL DEFAULT 'actor',
        email TEXT NOT NULL DEFAULT '',
        phone TEXT NOT NULL DEFAULT '',
        notes TEXT NOT NULL DEFAULT '',
        active INTEGER NOT NULL DEFAULT 1,
        created_at TEXT NOT NULL, updated_at TEXT NOT NULL
    )
    """,
    """
    CREATE TABLE rehearsals (
        id INTEGER PRIMARY KEY,
        production_id INTEGER NOT NULL
            REFERENCES productions (id),
        rehearsal_on TEXT NOT NULL, starts_at TEXT NOT NULL,
        ends_at TEXT NOT NULL, venue TEXT NOT NULL DEFAULT '',
        called_by TEXT NOT NULL, focus TEXT NOT NULL DEFAULT '',
        notes TEXT NOT NULL DEFAULT '',
        created_at TEXT NOT NULL, updated_at TEXT NOT NULL
    )
    """,
    "CREATE INDEX rehearsal_idx ON rehearsals (production_id, rehearsal_on)",
)

MIGRATION_2 = (
    """
    CREATE TABLE roles (
        id INTEGER PRIMARY KEY,
        production_id INTEGER NOT NULL
            REFERENCES productions (id),
        code TEXT NOT NULL, name TEXT NOT NULL,
        kind TEXT NOT NULL DEFAULT 'supporting',
        billing_order INTEGER NOT NULL DEFAULT 100,
        description TEXT NOT NULL DEFAULT '',
        notes TEXT NOT NULL DEFAULT '',
        active INTEGER NOT NULL DEFAULT 1,
        created_at TEXT NOT NULL, updated_at TEXT NOT NULL,
        UNIQUE (production_id, code)
    )
    """,
    """
    CREATE TABLE castings (
        id INTEGER PRIMARY KEY,
        role_id INTEGER NOT NULL REFERENCES roles (id),
        person_id INTEGER NOT NULL REFERENCES people (id),
        status TEXT NOT NULL DEFAULT 'offered',
        is_cover INTEGER NOT NULL DEFAULT 0,
        fee_cents INTEGER,
        notes TEXT NOT NULL DEFAULT '',
        created_at TEXT NOT NULL, updated_at TEXT NOT NULL
    )
    """,
    "CREATE INDEX role_idx ON roles (production_id, billing_order)",
    "CREATE INDEX casting_idx ON castings (role_id, status)",
    "CREATE INDEX casting_person_idx ON castings (person_id, status)",
)

MIGRATION_3 = (
    """
    CREATE TABLE venues (
        id INTEGER PRIMARY KEY, code TEXT NOT NULL UNIQUE,
        name TEXT NOT NULL, city TEXT NOT NULL DEFAULT '',
        address TEXT NOT NULL DEFAULT '',
        capacity INTEGER NOT NULL DEFAULT 0,
        stage_width_cm INTEGER, stage_depth_cm INTEGER,
        hire_cost_cents INTEGER,
        contact_name TEXT NOT NULL DEFAULT '',
        contact_email TEXT NOT NULL DEFAULT '',
        contact_phone TEXT NOT NULL DEFAULT '',
        access_notes TEXT NOT NULL DEFAULT '',
        notes TEXT NOT NULL DEFAULT '',
        active INTEGER NOT NULL DEFAULT 1,
        created_at TEXT NOT NULL, updated_at TEXT NOT NULL
    )
    """,
    """
    CREATE TABLE venue_bookings (
        id INTEGER PRIMARY KEY,
        venue_id INTEGER NOT NULL REFERENCES venues (id),
        production_id INTEGER REFERENCES productions (id),
        booking_on TEXT NOT NULL, starts_at TEXT NOT NULL,
        ends_at TEXT NOT NULL,
        purpose TEXT NOT NULL DEFAULT 'performance',
        status TEXT NOT NULL DEFAULT 'confirmed',
        notes TEXT NOT NULL DEFAULT '',
        created_at TEXT NOT NULL, updated_at TEXT NOT NULL
    )
    """,
    """
    CREATE TABLE venue_blackouts (
        id INTEGER PRIMARY KEY,
        venue_id INTEGER NOT NULL REFERENCES venues (id),
        starts_on TEXT NOT NULL, ends_on TEXT NOT NULL,
        reason TEXT NOT NULL DEFAULT '',
        created_at TEXT NOT NULL, updated_at TEXT NOT NULL
    )
    """,
    "CREATE INDEX venue_booking_idx ON venue_bookings (venue_id, booking_on)",
    "CREATE INDEX venue_blackout_idx ON venue_blackouts (venue_id, starts_on)",
)

MIGRATION_4 = (
    """
    CREATE TABLE props (
        id INTEGER PRIMARY KEY, code TEXT NOT NULL UNIQUE,
        name TEXT NOT NULL, category TEXT NOT NULL DEFAULT 'general',
        quantity INTEGER NOT NULL DEFAULT 1,
        condition TEXT NOT NULL DEFAULT 'good',
        location TEXT NOT NULL DEFAULT '',
        owner TEXT NOT NULL DEFAULT '',
        replacement_cost_cents INTEGER,
        notes TEXT NOT NULL DEFAULT '',
        active INTEGER NOT NULL DEFAULT 1,
        created_at TEXT NOT NULL, updated_at TEXT NOT NULL
    )
    """,
    """
    CREATE TABLE prop_assignments (
        id INTEGER PRIMARY KEY,
        prop_id INTEGER NOT NULL REFERENCES props (id),
        production_id INTEGER NOT NULL
            REFERENCES productions (id),
        scene TEXT NOT NULL DEFAULT '',
        quantity INTEGER NOT NULL DEFAULT 1,
        status TEXT NOT NULL DEFAULT 'reserved',
        needed_on TEXT, returned_on TEXT,
        notes TEXT NOT NULL DEFAULT '',
        created_at TEXT NOT NULL, updated_at TEXT NOT NULL
    )
    """,
    """
    CREATE TABLE costumes (
        id INTEGER PRIMARY KEY, code TEXT NOT NULL UNIQUE,
        name TEXT NOT NULL, size TEXT NOT NULL DEFAULT '',
        period TEXT NOT NULL DEFAULT '',
        condition TEXT NOT NULL DEFAULT 'good',
        cleaning_state TEXT NOT NULL DEFAULT 'clean',
        maker TEXT NOT NULL DEFAULT '',
        location TEXT NOT NULL DEFAULT '',
        cost_cents INTEGER,
        notes TEXT NOT NULL DEFAULT '',
        active INTEGER NOT NULL DEFAULT 1,
        created_at TEXT NOT NULL, updated_at TEXT NOT NULL
    )
    """,
    """
    CREATE TABLE costume_fittings (
        id INTEGER PRIMARY KEY,
        costume_id INTEGER NOT NULL REFERENCES costumes (id),
        person_id INTEGER NOT NULL REFERENCES people (id),
        production_id INTEGER NOT NULL
            REFERENCES productions (id),
        role_id INTEGER REFERENCES roles (id),
        fitting_on TEXT NOT NULL,
        status TEXT NOT NULL DEFAULT 'scheduled',
        measurements TEXT NOT NULL DEFAULT '',
        alteration_notes TEXT NOT NULL DEFAULT '',
        due_on TEXT,
        notes TEXT NOT NULL DEFAULT '',
        created_at TEXT NOT NULL, updated_at TEXT NOT NULL
    )
    """,
    "CREATE INDEX prop_assignment_idx ON prop_assignments (production_id, status)",
    "CREATE INDEX fitting_idx ON costume_fittings (production_id, status)",
)

MIGRATION_5 = (
    """
    CREATE TABLE performances (
        id INTEGER PRIMARY KEY,
        production_id INTEGER NOT NULL
            REFERENCES productions (id),
        venue_id INTEGER NOT NULL REFERENCES venues (id),
        performance_on TEXT NOT NULL, starts_at TEXT NOT NULL,
        doors_at TEXT,
        running_minutes INTEGER NOT NULL DEFAULT 120,
        interval_minutes INTEGER NOT NULL DEFAULT 20,
        status TEXT NOT NULL DEFAULT 'scheduled',
        capacity INTEGER NOT NULL DEFAULT 0,
        notes TEXT NOT NULL DEFAULT '',
        created_at TEXT NOT NULL, updated_at TEXT NOT NULL
    )
    """,
    """
    CREATE TABLE ticket_types (
        id INTEGER PRIMARY KEY,
        performance_id INTEGER NOT NULL
            REFERENCES performances (id),
        code TEXT NOT NULL, name TEXT NOT NULL,
        price_cents INTEGER NOT NULL DEFAULT 0,
        allocation INTEGER,
        active INTEGER NOT NULL DEFAULT 1,
        created_at TEXT NOT NULL, updated_at TEXT NOT NULL,
        UNIQUE (performance_id, code)
    )
    """,
    """
    CREATE TABLE ticket_sales (
        id INTEGER PRIMARY KEY,
        performance_id INTEGER NOT NULL
            REFERENCES performances (id),
        ticket_type_id INTEGER NOT NULL
            REFERENCES ticket_types (id),
        quantity INTEGER NOT NULL DEFAULT 1,
        unit_price_cents INTEGER NOT NULL DEFAULT 0,
        total_cents INTEGER NOT NULL DEFAULT 0,
        channel TEXT NOT NULL DEFAULT 'box_office',
        buyer_name TEXT NOT NULL DEFAULT '',
        buyer_email TEXT NOT NULL DEFAULT '',
        status TEXT NOT NULL DEFAULT 'confirmed',
        sold_on TEXT NOT NULL,
        notes TEXT NOT NULL DEFAULT '',
        created_at TEXT NOT NULL, updated_at TEXT NOT NULL
    )
    """,
    "CREATE INDEX performance_idx ON performances (production_id, performance_on)",
    "CREATE INDEX ticket_sale_idx ON ticket_sales (performance_id, status)",
)

MIGRATION_6 = (
    """
    CREATE TABLE rehearsal_calls (
        id INTEGER PRIMARY KEY,
        rehearsal_id INTEGER NOT NULL
            REFERENCES rehearsals (id),
        person_id INTEGER NOT NULL REFERENCES people (id),
        role_id INTEGER REFERENCES roles (id),
        call_time TEXT,
        status TEXT NOT NULL DEFAULT 'called',
        arrived_at TEXT,
        absence_reason TEXT NOT NULL DEFAULT '',
        notes TEXT NOT NULL DEFAULT '',
        created_at TEXT NOT NULL, updated_at TEXT NOT NULL,
        UNIQUE (rehearsal_id, person_id)
    )
    """,
    "CREATE INDEX call_rehearsal_idx ON rehearsal_calls (rehearsal_id, status)",
    "CREATE INDEX call_person_idx ON rehearsal_calls (person_id, status)",
)

MIGRATION_7 = (
    """
    CREATE TABLE scenes (
        id INTEGER PRIMARY KEY,
        production_id INTEGER NOT NULL
            REFERENCES productions (id),
        act_number INTEGER NOT NULL DEFAULT 1,
        scene_number INTEGER NOT NULL DEFAULT 1,
        title TEXT NOT NULL DEFAULT '',
        location TEXT NOT NULL DEFAULT '',
        estimated_minutes INTEGER,
        status TEXT NOT NULL DEFAULT 'planned',
        notes TEXT NOT NULL DEFAULT '',
        created_at TEXT NOT NULL, updated_at TEXT NOT NULL,
        UNIQUE (production_id, act_number, scene_number)
    )
    """,
    "CREATE INDEX scene_idx ON scenes (production_id, act_number, scene_number)",
)

MIGRATION_8 = (
    """
    CREATE TABLE action_items (
        id INTEGER PRIMARY KEY,
        production_id INTEGER NOT NULL
            REFERENCES productions (id),
        rehearsal_id INTEGER REFERENCES rehearsals (id),
        owner_id INTEGER REFERENCES people (id),
        title TEXT NOT NULL,
        category TEXT NOT NULL DEFAULT 'general',
        priority TEXT NOT NULL DEFAULT 'normal',
        status TEXT NOT NULL DEFAULT 'open',
        due_on TEXT, completed_on TEXT,
        notes TEXT NOT NULL DEFAULT '',
        created_at TEXT NOT NULL, updated_at TEXT NOT NULL
    )
    """,
    "CREATE INDEX action_idx ON action_items (production_id, status, due_on)",
    "CREATE INDEX action_owner_idx ON action_items (owner_id, status)",
)

MIGRATION_9 = (
    """
    CREATE TABLE budget_lines (
        id INTEGER PRIMARY KEY,
        production_id INTEGER NOT NULL
            REFERENCES productions (id),
        category TEXT NOT NULL,
        description TEXT NOT NULL DEFAULT '',
        planned_cents INTEGER NOT NULL DEFAULT 0,
        committed_cents INTEGER NOT NULL DEFAULT 0,
        actual_cents INTEGER NOT NULL DEFAULT 0,
        status TEXT NOT NULL DEFAULT 'draft',
        approved_by TEXT NOT NULL DEFAULT '',
        notes TEXT NOT NULL DEFAULT '',
        created_at TEXT NOT NULL, updated_at TEXT NOT NULL
    )
    """,
    "CREATE INDEX budget_idx ON budget_lines (production_id, category)",
)

MIGRATION_10 = (
    """
    CREATE TABLE milestones (
        id INTEGER PRIMARY KEY,
        production_id INTEGER NOT NULL
            REFERENCES productions (id),
        name TEXT NOT NULL,
        due_on TEXT NOT NULL,
        status TEXT NOT NULL DEFAULT 'pending',
        completed_on TEXT,
        owner_id INTEGER REFERENCES people (id),
        notes TEXT NOT NULL DEFAULT '',
        created_at TEXT NOT NULL, updated_at TEXT NOT NULL
    )
    """,
    """
    CREATE TABLE readiness_items (
        id INTEGER PRIMARY KEY,
        production_id INTEGER NOT NULL
            REFERENCES productions (id),
        area TEXT NOT NULL,
        item TEXT NOT NULL,
        status TEXT NOT NULL DEFAULT 'pending',
        checked_by TEXT NOT NULL DEFAULT '',
        checked_on TEXT,
        notes TEXT NOT NULL DEFAULT '',
        created_at TEXT NOT NULL, updated_at TEXT NOT NULL
    )
    """,
    "CREATE INDEX milestone_idx ON milestones (production_id, due_on)",
    "CREATE INDEX readiness_idx ON readiness_items (production_id, area)",
)

MIGRATION_11 = (
    """
    CREATE TABLE risks (
        id INTEGER PRIMARY KEY,
        production_id INTEGER NOT NULL
            REFERENCES productions (id),
        title TEXT NOT NULL,
        likelihood INTEGER NOT NULL DEFAULT 3,
        impact INTEGER NOT NULL DEFAULT 3,
        status TEXT NOT NULL DEFAULT 'open',
        mitigation TEXT NOT NULL DEFAULT '',
        owner_id INTEGER REFERENCES people (id),
        notes TEXT NOT NULL DEFAULT '',
        created_at TEXT NOT NULL, updated_at TEXT NOT NULL
    )
    """,
    """
    CREATE TABLE decisions (
        id INTEGER PRIMARY KEY,
        production_id INTEGER NOT NULL
            REFERENCES productions (id),
        decided_on TEXT NOT NULL,
        decision TEXT NOT NULL,
        decided_by TEXT NOT NULL,
        rationale TEXT NOT NULL DEFAULT '',
        notes TEXT NOT NULL DEFAULT '',
        created_at TEXT NOT NULL, updated_at TEXT NOT NULL
    )
    """,
    "CREATE INDEX risk_idx ON risks (production_id, status)",
    "CREATE INDEX decision_idx ON decisions (production_id, decided_on)",
)

MIGRATION_12 = (
    """
    CREATE TABLE production_assignments (
        id INTEGER PRIMARY KEY,
        production_id INTEGER NOT NULL
            REFERENCES productions (id),
        person_id INTEGER NOT NULL REFERENCES people (id),
        responsibility TEXT NOT NULL,
        fee_cents INTEGER,
        status TEXT NOT NULL DEFAULT 'engaged',
        starts_on TEXT, ends_on TEXT,
        notes TEXT NOT NULL DEFAULT '',
        created_at TEXT NOT NULL, updated_at TEXT NOT NULL
    )
    """,
    """
    CREATE TABLE rights_licences (
        id INTEGER PRIMARY KEY,
        production_id INTEGER NOT NULL
            REFERENCES productions (id),
        rights_holder TEXT NOT NULL,
        territory TEXT NOT NULL DEFAULT '',
        starts_on TEXT, ends_on TEXT,
        royalty_bp INTEGER NOT NULL DEFAULT 0,
        advance_cents INTEGER,
        status TEXT NOT NULL DEFAULT 'negotiating',
        notes TEXT NOT NULL DEFAULT '',
        created_at TEXT NOT NULL, updated_at TEXT NOT NULL
    )
    """,
    "CREATE INDEX assignment_idx ON production_assignments (production_id, status)",
    "CREATE INDEX rights_idx ON rights_licences (production_id, status)",
)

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

MIGRATION_19 = (
    """
    CREATE TABLE accounts (
        id INTEGER PRIMARY KEY,
        code TEXT NOT NULL UNIQUE,
        name TEXT NOT NULL,
        kind TEXT NOT NULL DEFAULT 'expense',
        notes TEXT NOT NULL DEFAULT '',
        active INTEGER NOT NULL DEFAULT 1,
        created_at TEXT NOT NULL, updated_at TEXT NOT NULL
    )
    """,
    "CREATE INDEX account_idx ON accounts (kind, code)",
)

MIGRATION_20 = (
    """
    CREATE TABLE journal_entries (
        id INTEGER PRIMARY KEY,
        entry_on TEXT NOT NULL,
        memo TEXT NOT NULL DEFAULT '',
        production_id INTEGER REFERENCES productions (id),
        status TEXT NOT NULL DEFAULT 'draft',
        reversal_of INTEGER REFERENCES journal_entries (id),
        notes TEXT NOT NULL DEFAULT '',
        created_at TEXT NOT NULL, updated_at TEXT NOT NULL
    )
    """,
    """
    CREATE TABLE journal_lines (
        id INTEGER PRIMARY KEY,
        entry_id INTEGER NOT NULL
            REFERENCES journal_entries (id),
        account_id INTEGER NOT NULL REFERENCES accounts (id),
        debit_cents INTEGER NOT NULL DEFAULT 0,
        credit_cents INTEGER NOT NULL DEFAULT 0,
        notes TEXT NOT NULL DEFAULT '',
        created_at TEXT NOT NULL, updated_at TEXT NOT NULL
    )
    """,
    "CREATE INDEX journal_idx ON journal_entries (entry_on, status)",
    "CREATE INDEX journal_line_idx ON journal_lines (entry_id, account_id)",
)

MIGRATION_21 = (
    """
    CREATE TABLE invoices (
        id INTEGER PRIMARY KEY,
        code TEXT NOT NULL UNIQUE,
        customer TEXT NOT NULL,
        production_id INTEGER REFERENCES productions (id),
        issued_on TEXT NOT NULL, due_on TEXT NOT NULL,
        amount_cents INTEGER NOT NULL DEFAULT 0,
        paid_cents INTEGER NOT NULL DEFAULT 0,
        status TEXT NOT NULL DEFAULT 'draft',
        notes TEXT NOT NULL DEFAULT '',
        created_at TEXT NOT NULL, updated_at TEXT NOT NULL
    )
    """,
    """
    CREATE TABLE bills (
        id INTEGER PRIMARY KEY,
        supplier TEXT NOT NULL,
        production_id INTEGER REFERENCES productions (id),
        category TEXT NOT NULL DEFAULT 'other',
        received_on TEXT NOT NULL, due_on TEXT NOT NULL,
        amount_cents INTEGER NOT NULL DEFAULT 0,
        paid_cents INTEGER NOT NULL DEFAULT 0,
        status TEXT NOT NULL DEFAULT 'received',
        notes TEXT NOT NULL DEFAULT '',
        created_at TEXT NOT NULL, updated_at TEXT NOT NULL
    )
    """,
    "CREATE INDEX invoice_idx ON invoices (status, due_on)",
    "CREATE INDEX bill_idx ON bills (status, due_on)",
)

MIGRATION_22 = (
    """
    CREATE TABLE payments (
        id INTEGER PRIMARY KEY,
        kind TEXT NOT NULL,
        invoice_id INTEGER REFERENCES invoices (id),
        bill_id INTEGER REFERENCES bills (id),
        paid_on TEXT NOT NULL,
        amount_cents INTEGER NOT NULL DEFAULT 0,
        method TEXT NOT NULL DEFAULT 'bank_transfer',
        reference TEXT NOT NULL DEFAULT '',
        notes TEXT NOT NULL DEFAULT '',
        created_at TEXT NOT NULL, updated_at TEXT NOT NULL
    )
    """,
    "CREATE INDEX payment_idx ON payments (kind, paid_on)",
)

MIGRATION_23: tuple[str, ...] = (
    """
    CREATE TABLE grants (
        id INTEGER PRIMARY KEY,
        code TEXT NOT NULL UNIQUE,
        funder TEXT NOT NULL,
        production_id INTEGER REFERENCES productions (id),
        amount_cents INTEGER NOT NULL DEFAULT 0,
        received_cents INTEGER NOT NULL DEFAULT 0,
        restricted INTEGER NOT NULL DEFAULT 0,
        purpose TEXT NOT NULL DEFAULT '',
        applied_on TEXT,
        decision_on TEXT,
        status TEXT NOT NULL DEFAULT 'draft',
        notes TEXT NOT NULL DEFAULT '',
        created_at TEXT NOT NULL, updated_at TEXT NOT NULL
    )
    """,
    "CREATE INDEX grant_idx ON grants (status, funder)",
)

MIGRATION_24: tuple[str, ...] = (
    """
    CREATE TABLE donors (
        id INTEGER PRIMARY KEY,
        name TEXT NOT NULL,
        email TEXT NOT NULL DEFAULT '',
        kind TEXT NOT NULL DEFAULT 'individual',
        active INTEGER NOT NULL DEFAULT 1,
        notes TEXT NOT NULL DEFAULT '',
        created_at TEXT NOT NULL, updated_at TEXT NOT NULL
    )
    """,
    """
    CREATE TABLE donations (
        id INTEGER PRIMARY KEY,
        donor_id INTEGER NOT NULL REFERENCES donors (id),
        production_id INTEGER REFERENCES productions (id),
        donated_on TEXT NOT NULL,
        amount_cents INTEGER NOT NULL DEFAULT 0,
        method TEXT NOT NULL DEFAULT 'bank_transfer',
        campaign TEXT NOT NULL DEFAULT '',
        status TEXT NOT NULL DEFAULT 'received',
        notes TEXT NOT NULL DEFAULT '',
        created_at TEXT NOT NULL, updated_at TEXT NOT NULL
    )
    """,
    "CREATE INDEX donation_idx ON donations (donor_id, donated_on)",
)

MIGRATION_25: tuple[str, ...] = (
    """
    CREATE TABLE bank_accounts (
        id INTEGER PRIMARY KEY,
        code TEXT NOT NULL UNIQUE, name TEXT NOT NULL,
        bank_name TEXT NOT NULL DEFAULT '',
        account_ref TEXT NOT NULL DEFAULT '',
        kind TEXT NOT NULL DEFAULT 'current',
        opening_cents INTEGER NOT NULL DEFAULT 0,
        active INTEGER NOT NULL DEFAULT 1,
        notes TEXT NOT NULL DEFAULT '',
        created_at TEXT NOT NULL, updated_at TEXT NOT NULL
    )
    """,
    """
    CREATE TABLE bank_statements (
        id INTEGER PRIMARY KEY,
        bank_account_id INTEGER NOT NULL
            REFERENCES bank_accounts (id),
        period_start TEXT NOT NULL, period_end TEXT NOT NULL,
        opening_cents INTEGER NOT NULL DEFAULT 0,
        closing_cents INTEGER NOT NULL DEFAULT 0,
        status TEXT NOT NULL DEFAULT 'open',
        notes TEXT NOT NULL DEFAULT '',
        created_at TEXT NOT NULL, updated_at TEXT NOT NULL
    )
    """,
    """
    CREATE TABLE bank_lines (
        id INTEGER PRIMARY KEY,
        statement_id INTEGER NOT NULL
            REFERENCES bank_statements (id),
        line_on TEXT NOT NULL, description TEXT NOT NULL,
        amount_cents INTEGER NOT NULL DEFAULT 0,
        reference TEXT NOT NULL DEFAULT '',
        status TEXT NOT NULL DEFAULT 'unmatched',
        matched_kind TEXT NOT NULL DEFAULT '',
        matched_id INTEGER,
        notes TEXT NOT NULL DEFAULT '',
        created_at TEXT NOT NULL, updated_at TEXT NOT NULL
    )
    """,
    "CREATE INDEX bank_line_idx ON bank_lines (statement_id, status)",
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
