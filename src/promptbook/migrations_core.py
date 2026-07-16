"""Schema migrations 63+: core depth registers.

Waitlist, budget transfers, credit notes, and ledger
period closes extend the original production, ticketing,
and finance tables rather than adding new domains.
"""

from __future__ import annotations

MIGRATION_63 = (
    """
    CREATE TABLE ticket_waitlist (
        id INTEGER PRIMARY KEY,
        performance_id INTEGER NOT NULL
            REFERENCES performances (id),
        buyer_name TEXT NOT NULL DEFAULT '',
        buyer_email TEXT NOT NULL,
        quantity INTEGER NOT NULL DEFAULT 1,
        status TEXT NOT NULL DEFAULT 'waiting',
        joined_on TEXT NOT NULL,
        offered_on TEXT,
        notes TEXT NOT NULL DEFAULT '',
        created_at TEXT NOT NULL, updated_at TEXT NOT NULL
    )
    """,
    "CREATE INDEX waitlist_idx ON ticket_waitlist (performance_id, status, joined_on)",
)

MIGRATION_64 = (
    """
    CREATE TABLE budget_transfers (
        id INTEGER PRIMARY KEY,
        production_id INTEGER NOT NULL
            REFERENCES productions (id),
        from_line_id INTEGER NOT NULL
            REFERENCES budget_lines (id),
        to_line_id INTEGER NOT NULL
            REFERENCES budget_lines (id),
        amount_cents INTEGER NOT NULL DEFAULT 0,
        reason TEXT NOT NULL DEFAULT '',
        transferred_on TEXT NOT NULL,
        approved_by TEXT NOT NULL DEFAULT '',
        notes TEXT NOT NULL DEFAULT '',
        created_at TEXT NOT NULL, updated_at TEXT NOT NULL
    )
    """,
    "CREATE INDEX budget_transfer_idx ON budget_transfers (production_id, transferred_on)",
)

MIGRATION_65 = (
    """
    CREATE TABLE credit_notes (
        id INTEGER PRIMARY KEY,
        invoice_id INTEGER NOT NULL REFERENCES invoices (id),
        amount_cents INTEGER NOT NULL DEFAULT 0,
        reason TEXT NOT NULL DEFAULT '',
        issued_on TEXT NOT NULL,
        status TEXT NOT NULL DEFAULT 'issued',
        notes TEXT NOT NULL DEFAULT '',
        created_at TEXT NOT NULL, updated_at TEXT NOT NULL
    )
    """,
    "CREATE INDEX credit_note_idx ON credit_notes (invoice_id, issued_on)",
)

MIGRATION_66 = (
    """
    CREATE TABLE period_closes (
        id INTEGER PRIMARY KEY,
        period TEXT NOT NULL UNIQUE,
        closed_by TEXT NOT NULL DEFAULT '',
        closed_on TEXT NOT NULL,
        status TEXT NOT NULL DEFAULT 'closed',
        notes TEXT NOT NULL DEFAULT '',
        created_at TEXT NOT NULL, updated_at TEXT NOT NULL
    )
    """,
    "CREATE INDEX period_close_idx ON period_closes (period, status)",
)

MIGRATION_67 = (
    """
    CREATE TABLE house_reports (
        id INTEGER PRIMARY KEY,
        performance_id INTEGER NOT NULL UNIQUE
            REFERENCES performances (id),
        house_count INTEGER NOT NULL DEFAULT 0,
        curtain_delay_minutes INTEGER NOT NULL DEFAULT 0,
        incidents TEXT NOT NULL DEFAULT '',
        reported_by TEXT NOT NULL DEFAULT '',
        reported_on TEXT NOT NULL,
        status TEXT NOT NULL DEFAULT 'filed',
        notes TEXT NOT NULL DEFAULT '',
        created_at TEXT NOT NULL, updated_at TEXT NOT NULL
    )
    """,
    "CREATE INDEX house_report_idx ON house_reports (reported_on, status)",
)

MIGRATION_68 = (
    """
    CREATE TABLE cast_changes (
        id INTEGER PRIMARY KEY,
        performance_id INTEGER NOT NULL
            REFERENCES performances (id),
        role_id INTEGER NOT NULL REFERENCES roles (id),
        person_id INTEGER NOT NULL REFERENCES people (id),
        reason TEXT NOT NULL DEFAULT '',
        announced_on TEXT NOT NULL,
        status TEXT NOT NULL DEFAULT 'announced',
        notes TEXT NOT NULL DEFAULT '',
        created_at TEXT NOT NULL, updated_at TEXT NOT NULL
    )
    """,
    "CREATE INDEX cast_change_idx ON cast_changes (performance_id, role_id)",
)

MIGRATION_69 = (
    """
    CREATE TABLE box_office_floats (
        id INTEGER PRIMARY KEY,
        performance_id INTEGER NOT NULL UNIQUE
            REFERENCES performances (id),
        opening_float_cents INTEGER NOT NULL DEFAULT 0,
        cash_takings_cents INTEGER NOT NULL DEFAULT 0,
        counted_cents INTEGER NOT NULL DEFAULT 0,
        counted_by TEXT NOT NULL DEFAULT '',
        counted_on TEXT NOT NULL,
        status TEXT NOT NULL DEFAULT 'counted',
        notes TEXT NOT NULL DEFAULT '',
        created_at TEXT NOT NULL, updated_at TEXT NOT NULL
    )
    """,
    "CREATE INDEX box_float_idx ON box_office_floats (counted_on, status)",
)

MIGRATION_70 = (
    """
    CREATE TABLE director_notes (
        id INTEGER PRIMARY KEY,
        rehearsal_id INTEGER NOT NULL
            REFERENCES rehearsals (id),
        person_id INTEGER REFERENCES people (id),
        note TEXT NOT NULL,
        priority TEXT NOT NULL DEFAULT 'normal',
        status TEXT NOT NULL DEFAULT 'open',
        addressed_on TEXT,
        notes TEXT NOT NULL DEFAULT '',
        created_at TEXT NOT NULL, updated_at TEXT NOT NULL
    )
    """,
    "CREATE INDEX director_note_idx ON director_notes (rehearsal_id, status)",
)

MIGRATION_71 = (
    """
    CREATE TABLE petty_cash_entries (
        id INTEGER PRIMARY KEY,
        production_id INTEGER NOT NULL
            REFERENCES productions (id),
        spent_on TEXT NOT NULL,
        category TEXT NOT NULL DEFAULT 'general',
        amount_cents INTEGER NOT NULL DEFAULT 0,
        receipt_ref TEXT NOT NULL DEFAULT '',
        spent_by TEXT NOT NULL DEFAULT '',
        status TEXT NOT NULL DEFAULT 'recorded',
        notes TEXT NOT NULL DEFAULT '',
        created_at TEXT NOT NULL, updated_at TEXT NOT NULL
    )
    """,
    "CREATE INDEX petty_cash_idx ON petty_cash_entries (production_id, spent_on)",
)

MIGRATION_72 = (
    """
    CREATE TABLE expense_claims (
        id INTEGER PRIMARY KEY,
        person_id INTEGER NOT NULL REFERENCES people (id),
        production_id INTEGER REFERENCES productions (id),
        submitted_on TEXT NOT NULL,
        category TEXT NOT NULL DEFAULT 'general',
        amount_cents INTEGER NOT NULL DEFAULT 0,
        receipt_ref TEXT NOT NULL DEFAULT '',
        status TEXT NOT NULL DEFAULT 'submitted',
        decided_on TEXT,
        notes TEXT NOT NULL DEFAULT '',
        created_at TEXT NOT NULL, updated_at TEXT NOT NULL
    )
    """,
    "CREATE INDEX expense_claim_idx ON expense_claims (person_id, status)",
)

MIGRATION_73 = (
    """
    CREATE TABLE programme_prints (
        id INTEGER PRIMARY KEY,
        performance_id INTEGER NOT NULL UNIQUE
            REFERENCES performances (id),
        printed_count INTEGER NOT NULL DEFAULT 0,
        distributed_count INTEGER NOT NULL DEFAULT 0,
        unit_cost_cents INTEGER NOT NULL DEFAULT 0,
        printed_on TEXT NOT NULL,
        status TEXT NOT NULL DEFAULT 'printed',
        notes TEXT NOT NULL DEFAULT '',
        created_at TEXT NOT NULL, updated_at TEXT NOT NULL
    )
    """,
    "CREATE INDEX programme_print_idx ON programme_prints (printed_on, status)",
)

MIGRATION_74 = (
    """
    CREATE TABLE bank_deposits (
        id INTEGER PRIMARY KEY,
        performance_id INTEGER NOT NULL
            REFERENCES performances (id),
        amount_cents INTEGER NOT NULL DEFAULT 0,
        deposited_on TEXT NOT NULL,
        reference TEXT NOT NULL DEFAULT '',
        deposited_by TEXT NOT NULL DEFAULT '',
        status TEXT NOT NULL DEFAULT 'deposited',
        notes TEXT NOT NULL DEFAULT '',
        created_at TEXT NOT NULL, updated_at TEXT NOT NULL
    )
    """,
    "CREATE INDEX bank_deposit_idx ON bank_deposits (performance_id, deposited_on)",
)

MIGRATION_75 = (
    """
    CREATE TABLE card_settlements (
        id INTEGER PRIMARY KEY,
        performance_id INTEGER NOT NULL
            REFERENCES performances (id),
        gross_cents INTEGER NOT NULL DEFAULT 0,
        fees_cents INTEGER NOT NULL DEFAULT 0,
        net_cents INTEGER NOT NULL DEFAULT 0,
        settled_on TEXT NOT NULL,
        reference TEXT NOT NULL DEFAULT '',
        status TEXT NOT NULL DEFAULT 'settled',
        notes TEXT NOT NULL DEFAULT '',
        created_at TEXT NOT NULL, updated_at TEXT NOT NULL
    )
    """,
    "CREATE INDEX card_settlement_idx ON card_settlements (performance_id, settled_on)",
)

MIGRATION_76 = (
    """
    CREATE TABLE costume_laundry (
        id INTEGER PRIMARY KEY,
        costume_id INTEGER NOT NULL REFERENCES costumes (id),
        sent_on TEXT NOT NULL,
        returned_on TEXT,
        cost_cents INTEGER NOT NULL DEFAULT 0,
        cleaner TEXT NOT NULL DEFAULT '',
        status TEXT NOT NULL DEFAULT 'sent',
        notes TEXT NOT NULL DEFAULT '',
        created_at TEXT NOT NULL, updated_at TEXT NOT NULL
    )
    """,
    "CREATE INDEX costume_laundry_idx ON costume_laundry (costume_id, status)",
)

MIGRATION_77 = (
    """
    CREATE TABLE prop_repairs (
        id INTEGER PRIMARY KEY,
        prop_id INTEGER NOT NULL REFERENCES props (id),
        reported_on TEXT NOT NULL,
        fault TEXT NOT NULL DEFAULT '',
        repaired_on TEXT,
        cost_cents INTEGER NOT NULL DEFAULT 0,
        repairer TEXT NOT NULL DEFAULT '',
        status TEXT NOT NULL DEFAULT 'reported',
        notes TEXT NOT NULL DEFAULT '',
        created_at TEXT NOT NULL, updated_at TEXT NOT NULL
    )
    """,
    "CREATE INDEX prop_repair_idx ON prop_repairs (prop_id, status)",
)

MIGRATION_78 = (
    """
    CREATE TABLE script_versions (
        id INTEGER PRIMARY KEY,
        production_id INTEGER NOT NULL
            REFERENCES productions (id),
        version_label TEXT NOT NULL,
        issued_on TEXT NOT NULL,
        page_count INTEGER NOT NULL DEFAULT 0,
        change_summary TEXT NOT NULL DEFAULT '',
        status TEXT NOT NULL DEFAULT 'issued',
        notes TEXT NOT NULL DEFAULT '',
        created_at TEXT NOT NULL, updated_at TEXT NOT NULL
    )
    """,
    "CREATE INDEX script_version_idx ON script_versions (production_id, issued_on)",
)

MIGRATION_79 = (
    """
    CREATE TABLE design_approvals (
        id INTEGER PRIMARY KEY,
        production_id INTEGER NOT NULL
            REFERENCES productions (id),
        area TEXT NOT NULL,
        approved_by TEXT NOT NULL DEFAULT '',
        approved_on TEXT NOT NULL,
        budget_cents INTEGER NOT NULL DEFAULT 0,
        status TEXT NOT NULL DEFAULT 'approved',
        notes TEXT NOT NULL DEFAULT '',
        created_at TEXT NOT NULL, updated_at TEXT NOT NULL
    )
    """,
    "CREATE INDEX design_approval_idx ON design_approvals (production_id, area)",
)

MIGRATION_80 = (
    """
    CREATE TABLE interval_orders (
        id INTEGER PRIMARY KEY,
        performance_id INTEGER NOT NULL
            REFERENCES performances (id),
        customer TEXT NOT NULL DEFAULT '',
        items TEXT NOT NULL DEFAULT '',
        total_cents INTEGER NOT NULL DEFAULT 0,
        status TEXT NOT NULL DEFAULT 'placed',
        notes TEXT NOT NULL DEFAULT '',
        created_at TEXT NOT NULL, updated_at TEXT NOT NULL
    )
    """,
    "CREATE INDEX interval_order_idx ON interval_orders (performance_id, status)",
)

MIGRATION_81 = (
    """
    CREATE TABLE ticket_exchanges (
        id INTEGER PRIMARY KEY,
        sale_id INTEGER NOT NULL
            REFERENCES ticket_sales (id),
        from_performance_id INTEGER NOT NULL
            REFERENCES performances (id),
        to_performance_id INTEGER NOT NULL
            REFERENCES performances (id),
        seats INTEGER NOT NULL DEFAULT 1,
        fee_cents INTEGER NOT NULL DEFAULT 0,
        exchanged_on TEXT NOT NULL,
        status TEXT NOT NULL DEFAULT 'completed',
        notes TEXT NOT NULL DEFAULT '',
        created_at TEXT NOT NULL, updated_at TEXT NOT NULL
    )
    """,
    "CREATE INDEX ticket_exchange_idx ON ticket_exchanges (sale_id, exchanged_on)",
)

MIGRATION_82 = (
    """
    CREATE TABLE cloakroom_tickets (
        id INTEGER PRIMARY KEY,
        performance_id INTEGER NOT NULL
            REFERENCES performances (id),
        ticket_number TEXT NOT NULL,
        items TEXT NOT NULL DEFAULT '',
        fee_cents INTEGER NOT NULL DEFAULT 0,
        status TEXT NOT NULL DEFAULT 'checked',
        notes TEXT NOT NULL DEFAULT '',
        created_at TEXT NOT NULL, updated_at TEXT NOT NULL
    )
    """,
    "CREATE INDEX cloakroom_idx ON cloakroom_tickets (performance_id, status)",
)

MIGRATION_83 = (
    """
    CREATE TABLE quick_changes (
        id INTEGER PRIMARY KEY,
        production_id INTEGER NOT NULL
            REFERENCES productions (id),
        person_id INTEGER NOT NULL
            REFERENCES people (id),
        from_costume TEXT NOT NULL DEFAULT '',
        to_costume TEXT NOT NULL DEFAULT '',
        scene_ref TEXT NOT NULL DEFAULT '',
        allowed_seconds INTEGER NOT NULL DEFAULT 60,
        dresser TEXT NOT NULL DEFAULT '',
        status TEXT NOT NULL DEFAULT 'planned',
        notes TEXT NOT NULL DEFAULT '',
        created_at TEXT NOT NULL, updated_at TEXT NOT NULL
    )
    """,
    "CREATE INDEX quick_change_idx ON quick_changes (production_id, person_id)",
)

MIGRATION_84 = (
    """
    CREATE TABLE dressing_room_assignments (
        id INTEGER PRIMARY KEY,
        production_id INTEGER NOT NULL
            REFERENCES productions (id),
        person_id INTEGER NOT NULL
            REFERENCES people (id),
        room TEXT NOT NULL,
        mirror_number INTEGER NOT NULL DEFAULT 0,
        status TEXT NOT NULL DEFAULT 'assigned',
        notes TEXT NOT NULL DEFAULT '',
        created_at TEXT NOT NULL, updated_at TEXT NOT NULL
    )
    """,
    "CREATE INDEX dressing_room_idx ON dressing_room_assignments (production_id, room)",
)

MIGRATION_85 = (
    """
    CREATE TABLE guest_list_entries (
        id INTEGER PRIMARY KEY,
        performance_id INTEGER NOT NULL
            REFERENCES performances (id),
        guest_name TEXT NOT NULL,
        host TEXT NOT NULL DEFAULT '',
        seats INTEGER NOT NULL DEFAULT 1,
        status TEXT NOT NULL DEFAULT 'listed',
        notes TEXT NOT NULL DEFAULT '',
        created_at TEXT NOT NULL, updated_at TEXT NOT NULL
    )
    """,
    "CREATE INDEX guest_list_idx ON guest_list_entries (performance_id, status)",
)

MIGRATION_86 = (
    """
    CREATE TABLE follow_spot_assignments (
        id INTEGER PRIMARY KEY,
        performance_id INTEGER NOT NULL
            REFERENCES performances (id),
        operator_name TEXT NOT NULL,
        position TEXT NOT NULL DEFAULT '',
        target_role TEXT NOT NULL DEFAULT '',
        status TEXT NOT NULL DEFAULT 'assigned',
        notes TEXT NOT NULL DEFAULT '',
        created_at TEXT NOT NULL, updated_at TEXT NOT NULL
    )
    """,
    "CREATE INDEX follow_spot_idx ON follow_spot_assignments (performance_id, position)",
)

MIGRATION_87 = (
    """
    CREATE TABLE stage_door_signins (
        id INTEGER PRIMARY KEY,
        performance_id INTEGER NOT NULL
            REFERENCES performances (id),
        person_id INTEGER NOT NULL
            REFERENCES people (id),
        signed_in_at TEXT NOT NULL,
        signed_out_at TEXT,
        status TEXT NOT NULL DEFAULT 'in_building',
        notes TEXT NOT NULL DEFAULT '',
        created_at TEXT NOT NULL, updated_at TEXT NOT NULL
    )
    """,
    "CREATE INDEX stage_door_idx ON stage_door_signins (performance_id, status)",
)

MIGRATION_88 = (
    """
    CREATE TABLE headset_loans (
        id INTEGER PRIMARY KEY,
        performance_id INTEGER NOT NULL
            REFERENCES performances (id),
        headset_number TEXT NOT NULL,
        borrower TEXT NOT NULL DEFAULT '',
        kind TEXT NOT NULL DEFAULT 'hearing_loop',
        deposit_cents INTEGER NOT NULL DEFAULT 0,
        status TEXT NOT NULL DEFAULT 'loaned',
        notes TEXT NOT NULL DEFAULT '',
        created_at TEXT NOT NULL, updated_at TEXT NOT NULL
    )
    """,
    "CREATE INDEX headset_loan_idx ON headset_loans (performance_id, status)",
)

MIGRATION_89 = (
    """
    CREATE TABLE first_aid_incidents (
        id INTEGER PRIMARY KEY,
        performance_id INTEGER NOT NULL
            REFERENCES performances (id),
        reported_at TEXT NOT NULL,
        location TEXT NOT NULL DEFAULT '',
        severity TEXT NOT NULL DEFAULT 'minor',
        treated_by TEXT NOT NULL DEFAULT '',
        ambulance_called INTEGER NOT NULL DEFAULT 0,
        status TEXT NOT NULL DEFAULT 'open',
        notes TEXT NOT NULL DEFAULT '',
        created_at TEXT NOT NULL, updated_at TEXT NOT NULL
    )
    """,
    "CREATE INDEX first_aid_idx ON first_aid_incidents (performance_id, severity)",
)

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
