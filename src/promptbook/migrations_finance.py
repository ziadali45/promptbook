"""Schema migrations 19-25: finance and bank reconciliation."""

from __future__ import annotations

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

