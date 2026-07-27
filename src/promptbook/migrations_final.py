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
