"""Depth-era migrations: commissions and later families."""

from __future__ import annotations

MIGRATION_44: tuple[str, ...] = (
    """
    CREATE TABLE commissions (
        id INTEGER PRIMARY KEY,
        code TEXT NOT NULL UNIQUE,
        title TEXT NOT NULL, writer TEXT NOT NULL,
        production_id INTEGER REFERENCES productions (id),
        fee_cents INTEGER NOT NULL DEFAULT 0,
        paid_cents INTEGER NOT NULL DEFAULT 0,
        commissioned_on TEXT, delivery_due_on TEXT,
        status TEXT NOT NULL DEFAULT 'briefed',
        notes TEXT NOT NULL DEFAULT '',
        created_at TEXT NOT NULL, updated_at TEXT NOT NULL
    )""",
    """
    CREATE TABLE commission_instalments (
        id INTEGER PRIMARY KEY,
        commission_id INTEGER NOT NULL
            REFERENCES commissions (id),
        label TEXT NOT NULL, due_on TEXT,
        amount_cents INTEGER NOT NULL DEFAULT 0,
        paid_on TEXT,
        status TEXT NOT NULL DEFAULT 'scheduled',
        notes TEXT NOT NULL DEFAULT '',
        created_at TEXT NOT NULL, updated_at TEXT NOT NULL
    )""",
    "CREATE INDEX instalment_commission_idx ON commission_instalments (commission_id, status)",
)


MIGRATION_45: tuple[str, ...] = (
    """
    CREATE TABLE young_performer_licences (
        id INTEGER PRIMARY KEY,
        code TEXT NOT NULL UNIQUE,
        person_id INTEGER NOT NULL REFERENCES people (id),
        production_id INTEGER REFERENCES productions (id),
        guardian TEXT NOT NULL DEFAULT '',
        issued_on TEXT, expires_on TEXT,
        max_hours_week INTEGER NOT NULL DEFAULT 12,
        status TEXT NOT NULL DEFAULT 'applied',
        notes TEXT NOT NULL DEFAULT '',
        created_at TEXT NOT NULL, updated_at TEXT NOT NULL
    )""",
    """
    CREATE TABLE chaperone_shifts (
        id INTEGER PRIMARY KEY,
        licence_id INTEGER NOT NULL
            REFERENCES young_performer_licences (id),
        chaperone_id INTEGER REFERENCES people (id),
        shift_on TEXT NOT NULL,
        starts_at TEXT NOT NULL, ends_at TEXT NOT NULL,
        venue TEXT NOT NULL DEFAULT '',
        status TEXT NOT NULL DEFAULT 'rostered',
        notes TEXT NOT NULL DEFAULT '',
        created_at TEXT NOT NULL, updated_at TEXT NOT NULL
    )""",
    "CREATE INDEX chaperone_licence_idx ON chaperone_shifts (licence_id, shift_on)",
)


MIGRATION_46: tuple[str, ...] = (
    """
    CREATE TABLE seat_sections (
        id INTEGER PRIMARY KEY,
        code TEXT NOT NULL UNIQUE,
        venue_id INTEGER NOT NULL REFERENCES venues (id),
        name TEXT NOT NULL,
        capacity INTEGER NOT NULL DEFAULT 0,
        price_cents INTEGER NOT NULL DEFAULT 0,
        active INTEGER NOT NULL DEFAULT 1,
        notes TEXT NOT NULL DEFAULT '',
        created_at TEXT NOT NULL, updated_at TEXT NOT NULL
    )""",
    """
    CREATE TABLE seat_holds (
        id INTEGER PRIMARY KEY,
        section_id INTEGER NOT NULL
            REFERENCES seat_sections (id),
        performance_id INTEGER NOT NULL
            REFERENCES performances (id),
        holder TEXT NOT NULL,
        seats INTEGER NOT NULL DEFAULT 1,
        held_on TEXT NOT NULL, expires_on TEXT,
        status TEXT NOT NULL DEFAULT 'held',
        notes TEXT NOT NULL DEFAULT '',
        created_at TEXT NOT NULL, updated_at TEXT NOT NULL
    )""",
    "CREATE INDEX hold_section_idx ON seat_holds (section_id, performance_id, status)",
)


MIGRATION_47: tuple[str, ...] = (
    """
    CREATE TABLE music_works (
        id INTEGER PRIMARY KEY,
        code TEXT NOT NULL UNIQUE,
        title TEXT NOT NULL, composer TEXT NOT NULL,
        publisher TEXT NOT NULL DEFAULT '',
        royalty_bp INTEGER NOT NULL DEFAULT 0,
        duration_minutes INTEGER NOT NULL DEFAULT 0,
        active INTEGER NOT NULL DEFAULT 1,
        notes TEXT NOT NULL DEFAULT '',
        created_at TEXT NOT NULL, updated_at TEXT NOT NULL
    )""",
    """
    CREATE TABLE music_usages (
        id INTEGER PRIMARY KEY,
        work_id INTEGER NOT NULL REFERENCES music_works (id),
        production_id INTEGER NOT NULL
            REFERENCES productions (id),
        performance_id INTEGER REFERENCES performances (id),
        used_on TEXT NOT NULL,
        gross_cents INTEGER NOT NULL DEFAULT 0,
        royalty_cents INTEGER NOT NULL DEFAULT 0,
        status TEXT NOT NULL DEFAULT 'planned',
        notes TEXT NOT NULL DEFAULT '',
        created_at TEXT NOT NULL, updated_at TEXT NOT NULL
    )""",
    "CREATE INDEX music_usage_idx ON music_usages (work_id, production_id, status)",
)


MIGRATION_48: tuple[str, ...] = (
    """
    CREATE TABLE purchase_orders (
        id INTEGER PRIMARY KEY,
        code TEXT NOT NULL UNIQUE,
        supplier TEXT NOT NULL,
        production_id INTEGER REFERENCES productions (id),
        ordered_on TEXT, needed_on TEXT,
        total_cents INTEGER NOT NULL DEFAULT 0,
        approved_by TEXT NOT NULL DEFAULT '',
        status TEXT NOT NULL DEFAULT 'draft',
        notes TEXT NOT NULL DEFAULT '',
        created_at TEXT NOT NULL, updated_at TEXT NOT NULL
    )""",
    """
    CREATE TABLE purchase_order_lines (
        id INTEGER PRIMARY KEY,
        order_id INTEGER NOT NULL
            REFERENCES purchase_orders (id),
        description TEXT NOT NULL,
        quantity INTEGER NOT NULL DEFAULT 1,
        unit_price_cents INTEGER NOT NULL DEFAULT 0,
        received_quantity INTEGER NOT NULL DEFAULT 0,
        status TEXT NOT NULL DEFAULT 'open',
        notes TEXT NOT NULL DEFAULT '',
        created_at TEXT NOT NULL, updated_at TEXT NOT NULL
    )""",
    "CREATE INDEX po_line_idx ON purchase_order_lines (order_id, status)",
)


MIGRATION_49: tuple[str, ...] = (
    """
    CREATE TABLE board_meetings (
        id INTEGER PRIMARY KEY,
        code TEXT NOT NULL UNIQUE,
        title TEXT NOT NULL,
        meeting_on TEXT NOT NULL,
        chair TEXT NOT NULL DEFAULT '',
        quorum_required INTEGER NOT NULL DEFAULT 3,
        attendees_count INTEGER NOT NULL DEFAULT 0,
        status TEXT NOT NULL DEFAULT 'scheduled',
        notes TEXT NOT NULL DEFAULT '',
        created_at TEXT NOT NULL, updated_at TEXT NOT NULL
    )""",
    """
    CREATE TABLE board_actions (
        id INTEGER PRIMARY KEY,
        meeting_id INTEGER NOT NULL
            REFERENCES board_meetings (id),
        owner TEXT NOT NULL,
        action TEXT NOT NULL,
        due_on TEXT, completed_on TEXT,
        status TEXT NOT NULL DEFAULT 'open',
        notes TEXT NOT NULL DEFAULT '',
        created_at TEXT NOT NULL, updated_at TEXT NOT NULL
    )""",
    "CREATE INDEX board_action_idx ON board_actions (meeting_id, status, due_on)",
)


MIGRATION_50: tuple[str, ...] = (
    """
    CREATE TABLE privacy_requests (
        id INTEGER PRIMARY KEY,
        code TEXT NOT NULL UNIQUE,
        subject_name TEXT NOT NULL,
        kind TEXT NOT NULL,
        owner TEXT NOT NULL DEFAULT '',
        identity_verified INTEGER NOT NULL DEFAULT 0,
        received_on TEXT NOT NULL, due_on TEXT,
        completed_on TEXT,
        outcome_reason TEXT NOT NULL DEFAULT '',
        status TEXT NOT NULL DEFAULT 'received',
        notes TEXT NOT NULL DEFAULT '',
        created_at TEXT NOT NULL, updated_at TEXT NOT NULL
    )""",
    """
    CREATE TABLE privacy_request_steps (
        id INTEGER PRIMARY KEY,
        request_id INTEGER NOT NULL
            REFERENCES privacy_requests (id),
        label TEXT NOT NULL,
        owner TEXT NOT NULL DEFAULT '',
        due_on TEXT, completed_on TEXT,
        status TEXT NOT NULL DEFAULT 'open',
        notes TEXT NOT NULL DEFAULT '',
        created_at TEXT NOT NULL, updated_at TEXT NOT NULL
    )""",
    "CREATE INDEX privacy_step_idx ON privacy_request_steps (request_id, status, due_on)",
)


MIGRATION_51: tuple[str, ...] = (
    """
    CREATE TABLE gala_events (
        id INTEGER PRIMARY KEY,
        code TEXT NOT NULL UNIQUE,
        title TEXT NOT NULL,
        venue_id INTEGER REFERENCES venues (id),
        production_id INTEGER REFERENCES productions (id),
        event_on TEXT NOT NULL,
        target_cents INTEGER NOT NULL DEFAULT 0,
        raised_cents INTEGER NOT NULL DEFAULT 0,
        status TEXT NOT NULL DEFAULT 'planned',
        notes TEXT NOT NULL DEFAULT '',
        created_at TEXT NOT NULL, updated_at TEXT NOT NULL
    )""",
    """
    CREATE TABLE auction_lots (
        id INTEGER PRIMARY KEY,
        event_id INTEGER NOT NULL
            REFERENCES gala_events (id),
        donor TEXT NOT NULL,
        title TEXT NOT NULL,
        reserve_cents INTEGER NOT NULL DEFAULT 0,
        winning_bid_cents INTEGER NOT NULL DEFAULT 0,
        winner TEXT NOT NULL DEFAULT '',
        status TEXT NOT NULL DEFAULT 'pledged',
        notes TEXT NOT NULL DEFAULT '',
        created_at TEXT NOT NULL, updated_at TEXT NOT NULL
    )""",
    "CREATE INDEX auction_lot_idx ON auction_lots (event_id, status)",
)


MIGRATION_52: tuple[str, ...] = (
    """
    CREATE TABLE fixed_assets (
        id INTEGER PRIMARY KEY,
        code TEXT NOT NULL UNIQUE,
        name TEXT NOT NULL,
        category TEXT NOT NULL DEFAULT 'equipment',
        location TEXT NOT NULL DEFAULT '',
        production_id INTEGER REFERENCES productions (id),
        acquired_on TEXT NOT NULL,
        cost_cents INTEGER NOT NULL DEFAULT 0,
        residual_cents INTEGER NOT NULL DEFAULT 0,
        useful_life_months INTEGER NOT NULL DEFAULT 60,
        accumulated_cents INTEGER NOT NULL DEFAULT 0,
        disposed_on TEXT,
        status TEXT NOT NULL DEFAULT 'in_use',
        notes TEXT NOT NULL DEFAULT '',
        created_at TEXT NOT NULL, updated_at TEXT NOT NULL
    )""",
    """
    CREATE TABLE depreciation_entries (
        id INTEGER PRIMARY KEY,
        asset_id INTEGER NOT NULL
            REFERENCES fixed_assets (id),
        period_on TEXT NOT NULL,
        amount_cents INTEGER NOT NULL DEFAULT 0,
        method TEXT NOT NULL DEFAULT 'straight_line',
        status TEXT NOT NULL DEFAULT 'posted',
        notes TEXT NOT NULL DEFAULT '',
        created_at TEXT NOT NULL, updated_at TEXT NOT NULL
    )""",
    "CREATE INDEX depreciation_asset_idx ON depreciation_entries (asset_id, period_on, status)",
)
