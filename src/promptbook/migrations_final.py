"""Schema migrations 90+: final core depth registers.

Understudy swaps through recording consents extend the
production, performance, ticketing, finance, and
rehearsal tables; split from migrations_core so neither
era module grows past a few hundred lines.
"""

from __future__ import annotations

MIGRATION_90 = (
    """
    CREATE TABLE understudy_swaps (
        id INTEGER PRIMARY KEY,
        performance_id INTEGER NOT NULL
            REFERENCES performances (id),
        role_id INTEGER NOT NULL REFERENCES roles (id),
        person_id INTEGER NOT NULL REFERENCES people (id),
        reason TEXT NOT NULL DEFAULT 'illness',
        announced INTEGER NOT NULL DEFAULT 0,
        status TEXT NOT NULL DEFAULT 'confirmed',
        notes TEXT NOT NULL DEFAULT '',
        created_at TEXT NOT NULL, updated_at TEXT NOT NULL
    )
    """,
    "CREATE INDEX understudy_idx ON understudy_swaps (performance_id, role_id)",
)

MIGRATION_91 = (
    """
    CREATE TABLE ticket_refund_requests (
        id INTEGER PRIMARY KEY,
        sale_id INTEGER NOT NULL REFERENCES ticket_sales (id),
        requested_on TEXT NOT NULL,
        seats INTEGER NOT NULL DEFAULT 1,
        amount_cents INTEGER NOT NULL DEFAULT 0,
        reason TEXT NOT NULL DEFAULT 'customer_request',
        status TEXT NOT NULL DEFAULT 'pending',
        decided_by TEXT NOT NULL DEFAULT '',
        notes TEXT NOT NULL DEFAULT '',
        created_at TEXT NOT NULL, updated_at TEXT NOT NULL
    )
    """,
    "CREATE INDEX refund_req_idx ON ticket_refund_requests (sale_id, status)",
)

MIGRATION_92 = (
    """
    CREATE TABLE rehearsal_fight_calls (
        id INTEGER PRIMARY KEY,
        rehearsal_id INTEGER NOT NULL
            REFERENCES rehearsals (id),
        fight_director TEXT NOT NULL DEFAULT '',
        participants INTEGER NOT NULL DEFAULT 0,
        weapons_checked INTEGER NOT NULL DEFAULT 0,
        duration_minutes INTEGER NOT NULL DEFAULT 0,
        status TEXT NOT NULL DEFAULT 'scheduled',
        notes TEXT NOT NULL DEFAULT '',
        created_at TEXT NOT NULL, updated_at TEXT NOT NULL
    )
    """,
    "CREATE INDEX fight_call_idx ON rehearsal_fight_calls (rehearsal_id, status)",
)

MIGRATION_93 = (
    """
    CREATE TABLE royalty_statements (
        id INTEGER PRIMARY KEY,
        production_id INTEGER NOT NULL
            REFERENCES productions (id),
        period_label TEXT NOT NULL,
        gross_cents INTEGER NOT NULL DEFAULT 0,
        rate_bp INTEGER NOT NULL DEFAULT 0,
        royalty_cents INTEGER NOT NULL DEFAULT 0,
        issued_on TEXT,
        status TEXT NOT NULL DEFAULT 'draft',
        notes TEXT NOT NULL DEFAULT '',
        created_at TEXT NOT NULL, updated_at TEXT NOT NULL
    )
    """,
    "CREATE INDEX royalty_idx ON royalty_statements (production_id, period_label)",
)

MIGRATION_94 = (
    """
    CREATE TABLE invoice_reminders (
        id INTEGER PRIMARY KEY,
        invoice_id INTEGER NOT NULL REFERENCES invoices (id),
        sent_on TEXT NOT NULL,
        channel TEXT NOT NULL DEFAULT 'email',
        amount_due_cents INTEGER NOT NULL DEFAULT 0,
        status TEXT NOT NULL DEFAULT 'sent',
        notes TEXT NOT NULL DEFAULT '',
        created_at TEXT NOT NULL, updated_at TEXT NOT NULL
    )
    """,
    "CREATE INDEX reminder_idx ON invoice_reminders (invoice_id, sent_on)",
)

MIGRATION_95 = (
    """
    CREATE TABLE rehearsal_late_arrivals (
        id INTEGER PRIMARY KEY,
        rehearsal_id INTEGER NOT NULL
            REFERENCES rehearsals (id),
        person_id INTEGER NOT NULL REFERENCES people (id),
        minutes_late INTEGER NOT NULL DEFAULT 0,
        reason TEXT NOT NULL DEFAULT 'transport',
        excused INTEGER NOT NULL DEFAULT 0,
        status TEXT NOT NULL DEFAULT 'recorded',
        notes TEXT NOT NULL DEFAULT '',
        created_at TEXT NOT NULL, updated_at TEXT NOT NULL
    )
    """,
    "CREATE INDEX late_idx ON rehearsal_late_arrivals (rehearsal_id, person_id)",
)

MIGRATION_96 = (
    """
    CREATE TABLE box_office_shifts (
        id INTEGER PRIMARY KEY,
        performance_id INTEGER NOT NULL
            REFERENCES performances (id),
        cashier TEXT NOT NULL,
        opened_at TEXT NOT NULL,
        closed_at TEXT,
        expected_cents INTEGER NOT NULL DEFAULT 0,
        counted_cents INTEGER NOT NULL DEFAULT 0,
        status TEXT NOT NULL DEFAULT 'open',
        notes TEXT NOT NULL DEFAULT '',
        created_at TEXT NOT NULL, updated_at TEXT NOT NULL
    )
    """,
    "CREATE INDEX shift_idx ON box_office_shifts (performance_id, cashier)",
)

MIGRATION_97 = (
    """
    CREATE TABLE production_load_ins (
        id INTEGER PRIMARY KEY,
        production_id INTEGER NOT NULL
            REFERENCES productions (id),
        venue_id INTEGER NOT NULL REFERENCES venues (id),
        load_in_on TEXT NOT NULL,
        crew_size INTEGER NOT NULL DEFAULT 0,
        truck_count INTEGER NOT NULL DEFAULT 0,
        status TEXT NOT NULL DEFAULT 'planned',
        notes TEXT NOT NULL DEFAULT '',
        created_at TEXT NOT NULL, updated_at TEXT NOT NULL
    )
    """,
    "CREATE INDEX load_in_idx ON production_load_ins (production_id, load_in_on)",
)

MIGRATION_98 = (
    """
    CREATE TABLE ticket_price_changes (
        id INTEGER PRIMARY KEY,
        ticket_type_id INTEGER NOT NULL
            REFERENCES ticket_types (id),
        changed_on TEXT NOT NULL,
        old_price_cents INTEGER NOT NULL DEFAULT 0,
        new_price_cents INTEGER NOT NULL DEFAULT 0,
        reason TEXT NOT NULL DEFAULT 'dynamic',
        status TEXT NOT NULL DEFAULT 'applied',
        notes TEXT NOT NULL DEFAULT '',
        created_at TEXT NOT NULL, updated_at TEXT NOT NULL
    )
    """,
    "CREATE INDEX price_idx ON ticket_price_changes (ticket_type_id, changed_on)",
)

MIGRATION_99 = (
    """
    CREATE TABLE grant_claims (
        id INTEGER PRIMARY KEY,
        grant_id INTEGER NOT NULL REFERENCES grants (id),
        claimed_on TEXT NOT NULL,
        amount_cents INTEGER NOT NULL DEFAULT 0,
        evidence_ref TEXT NOT NULL DEFAULT '',
        status TEXT NOT NULL DEFAULT 'submitted',
        notes TEXT NOT NULL DEFAULT '',
        created_at TEXT NOT NULL, updated_at TEXT NOT NULL
    )
    """,
    "CREATE INDEX claim_idx ON grant_claims (grant_id, status)",
)

MIGRATION_100 = (
    """
    CREATE TABLE rehearsal_scene_timings (
        id INTEGER PRIMARY KEY,
        rehearsal_id INTEGER NOT NULL
            REFERENCES rehearsals (id),
        scene_id INTEGER NOT NULL REFERENCES scenes (id),
        timed_seconds INTEGER NOT NULL DEFAULT 0,
        target_seconds INTEGER NOT NULL DEFAULT 0,
        status TEXT NOT NULL DEFAULT 'timed',
        notes TEXT NOT NULL DEFAULT '',
        created_at TEXT NOT NULL, updated_at TEXT NOT NULL
    )
    """,
    "CREATE INDEX timing_idx ON rehearsal_scene_timings (rehearsal_id, scene_id)",
)

MIGRATION_101 = (
    """
    CREATE TABLE performance_crew_calls (
        id INTEGER PRIMARY KEY,
        performance_id INTEGER NOT NULL
            REFERENCES performances (id),
        department TEXT NOT NULL,
        call_at TEXT NOT NULL,
        headcount INTEGER NOT NULL DEFAULT 0,
        arrived_count INTEGER NOT NULL DEFAULT 0,
        status TEXT NOT NULL DEFAULT 'called',
        notes TEXT NOT NULL DEFAULT '',
        created_at TEXT NOT NULL, updated_at TEXT NOT NULL
    )
    """,
    "CREATE INDEX crew_idx ON performance_crew_calls (performance_id, department)",
)

MIGRATION_102 = (
    """
    CREATE TABLE bill_approvals (
        id INTEGER PRIMARY KEY,
        bill_id INTEGER NOT NULL REFERENCES bills (id),
        approver TEXT NOT NULL,
        decided_on TEXT NOT NULL,
        amount_cents INTEGER NOT NULL DEFAULT 0,
        status TEXT NOT NULL DEFAULT 'approved',
        notes TEXT NOT NULL DEFAULT '',
        created_at TEXT NOT NULL, updated_at TEXT NOT NULL
    )
    """,
    "CREATE INDEX approval_idx ON bill_approvals (bill_id, status)",
)

MIGRATION_103 = (
    """
    CREATE TABLE production_budget_reviews (
        id INTEGER PRIMARY KEY,
        production_id INTEGER NOT NULL
            REFERENCES productions (id),
        reviewed_on TEXT NOT NULL,
        reviewer TEXT NOT NULL,
        planned_cents INTEGER NOT NULL DEFAULT 0,
        actual_cents INTEGER NOT NULL DEFAULT 0,
        status TEXT NOT NULL DEFAULT 'reviewed',
        notes TEXT NOT NULL DEFAULT '',
        created_at TEXT NOT NULL, updated_at TEXT NOT NULL
    )
    """,
    "CREATE INDEX review_idx ON production_budget_reviews (production_id, reviewed_on)",
)

MIGRATION_104 = (
    """
    CREATE TABLE ticket_comp_approvals (
        id INTEGER PRIMARY KEY,
        performance_id INTEGER NOT NULL
            REFERENCES performances (id),
        requested_by TEXT NOT NULL,
        seats INTEGER NOT NULL DEFAULT 1,
        reason TEXT NOT NULL DEFAULT 'press',
        approved_by TEXT NOT NULL DEFAULT '',
        status TEXT NOT NULL DEFAULT 'pending',
        notes TEXT NOT NULL DEFAULT '',
        created_at TEXT NOT NULL, updated_at TEXT NOT NULL
    )
    """,
    "CREATE INDEX comp_idx ON ticket_comp_approvals (performance_id, status)",
)

MIGRATION_105 = (
    """
    CREATE TABLE performance_latecomer_holds (
        id INTEGER PRIMARY KEY,
        performance_id INTEGER NOT NULL
            REFERENCES performances (id),
        party_name TEXT NOT NULL,
        seats INTEGER NOT NULL DEFAULT 1,
        held_until TEXT NOT NULL,
        status TEXT NOT NULL DEFAULT 'held',
        notes TEXT NOT NULL DEFAULT '',
        created_at TEXT NOT NULL, updated_at TEXT NOT NULL
    )
    """,
    "CREATE INDEX hold_idx ON performance_latecomer_holds (performance_id, status)",
)

MIGRATION_106 = (
    """
    CREATE TABLE invoice_payment_plans (
        id INTEGER PRIMARY KEY,
        invoice_id INTEGER NOT NULL REFERENCES invoices (id),
        instalments INTEGER NOT NULL DEFAULT 1,
        instalment_cents INTEGER NOT NULL DEFAULT 0,
        first_due_on TEXT NOT NULL,
        paid_instalments INTEGER NOT NULL DEFAULT 0,
        status TEXT NOT NULL DEFAULT 'active',
        notes TEXT NOT NULL DEFAULT '',
        created_at TEXT NOT NULL, updated_at TEXT NOT NULL
    )
    """,
    "CREATE INDEX plan_idx ON invoice_payment_plans (invoice_id, status)",
)

MIGRATION_107 = (
    """
    CREATE TABLE rehearsal_room_setups (
        id INTEGER PRIMARY KEY,
        rehearsal_id INTEGER NOT NULL
            REFERENCES rehearsals (id),
        layout TEXT NOT NULL DEFAULT 'thrust',
        chairs INTEGER NOT NULL DEFAULT 0,
        tables INTEGER NOT NULL DEFAULT 0,
        setup_minutes INTEGER NOT NULL DEFAULT 0,
        status TEXT NOT NULL DEFAULT 'planned',
        notes TEXT NOT NULL DEFAULT '',
        created_at TEXT NOT NULL, updated_at TEXT NOT NULL
    )
    """,
    "CREATE INDEX setup_idx ON rehearsal_room_setups (rehearsal_id, layout)",
)

MIGRATION_108 = (
    """
    CREATE TABLE production_photo_calls (
        id INTEGER PRIMARY KEY,
        production_id INTEGER NOT NULL
            REFERENCES productions (id),
        called_on TEXT NOT NULL,
        photographer TEXT NOT NULL DEFAULT '',
        scenes_planned INTEGER NOT NULL DEFAULT 0,
        scenes_shot INTEGER NOT NULL DEFAULT 0,
        status TEXT NOT NULL DEFAULT 'planned',
        notes TEXT NOT NULL DEFAULT '',
        created_at TEXT NOT NULL, updated_at TEXT NOT NULL
    )
    """,
    "CREATE INDEX photo_idx ON production_photo_calls (production_id, called_on)",
)

MIGRATION_109 = (
    """
    CREATE TABLE box_office_discrepancies (
        id INTEGER PRIMARY KEY,
        performance_id INTEGER NOT NULL
            REFERENCES performances (id),
        reported_on TEXT NOT NULL,
        expected_cents INTEGER NOT NULL DEFAULT 0,
        counted_cents INTEGER NOT NULL DEFAULT 0,
        explained_by TEXT NOT NULL DEFAULT '',
        status TEXT NOT NULL DEFAULT 'open',
        notes TEXT NOT NULL DEFAULT '',
        created_at TEXT NOT NULL, updated_at TEXT NOT NULL
    )
    """,
    "CREATE INDEX discrepancy_idx ON box_office_discrepancies (performance_id, status)",
)

MIGRATION_110 = (
    """
    CREATE TABLE performance_recording_consents (
        id INTEGER PRIMARY KEY,
        production_id INTEGER NOT NULL
            REFERENCES productions (id),
        person_id INTEGER NOT NULL REFERENCES people (id),
        scope TEXT NOT NULL DEFAULT 'archive',
        granted_on TEXT NOT NULL,
        expires_on TEXT,
        status TEXT NOT NULL DEFAULT 'granted',
        notes TEXT NOT NULL DEFAULT '',
        created_at TEXT NOT NULL, updated_at TEXT NOT NULL
    )
    """,
    "CREATE INDEX consent_idx ON performance_recording_consents (production_id, person_id)",
)

MIGRATION_111 = (
    """
    CREATE TABLE finance_cash_counts (
        id INTEGER PRIMARY KEY,
        counted_on TEXT NOT NULL,
        counted_by TEXT NOT NULL,
        expected_cents INTEGER NOT NULL DEFAULT 0,
        counted_cents INTEGER NOT NULL DEFAULT 0,
        status TEXT NOT NULL DEFAULT 'counted',
        notes TEXT NOT NULL DEFAULT '',
        created_at TEXT NOT NULL, updated_at TEXT NOT NULL
    )
    """,
    "CREATE INDEX cash_idx ON finance_cash_counts (counted_on, status)",
)

MIGRATION_112 = (
    """
    CREATE TABLE ticket_seat_upgrades (
        id INTEGER PRIMARY KEY,
        sale_id INTEGER NOT NULL REFERENCES ticket_sales (id),
        upgraded_on TEXT NOT NULL,
        from_section TEXT NOT NULL DEFAULT '',
        to_section TEXT NOT NULL DEFAULT '',
        fee_cents INTEGER NOT NULL DEFAULT 0,
        status TEXT NOT NULL DEFAULT 'applied',
        notes TEXT NOT NULL DEFAULT '',
        created_at TEXT NOT NULL, updated_at TEXT NOT NULL
    )
    """,
    "CREATE INDEX upgrade_idx ON ticket_seat_upgrades (sale_id, status)",
)

MIGRATION_113 = (
    """
    CREATE TABLE rehearsal_warmups (
        id INTEGER PRIMARY KEY,
        rehearsal_id INTEGER NOT NULL
            REFERENCES rehearsals (id),
        led_by TEXT NOT NULL DEFAULT '',
        kind TEXT NOT NULL DEFAULT 'vocal',
        minutes INTEGER NOT NULL DEFAULT 0,
        participants INTEGER NOT NULL DEFAULT 0,
        status TEXT NOT NULL DEFAULT 'planned',
        notes TEXT NOT NULL DEFAULT '',
        created_at TEXT NOT NULL, updated_at TEXT NOT NULL
    )
    """,
    "CREATE INDEX warmup_idx ON rehearsal_warmups (rehearsal_id, kind)",
)
