"""Finance analytics: receivables, payables, grants, donations."""

from __future__ import annotations

from typing import Any

from promptbook.analytics_common import share_bp, window
from promptbook.finance_reports import donations_by_campaign, grant_pipeline, period_comparison
from promptbook.ledger_reports import journal_activity
from promptbook.receivables_reports import payables_by_supplier, receivables_by_customer
from promptbook.store import Conn, query_dicts

__all__ = [
    "donations_by_campaign",
    "grant_pipeline",
    "journal_activity",
    "payables_by_supplier",
    "period_comparison",
    "receivables_by_customer",
]


def bank_reconciliation_health(conn: Conn) -> list[dict[str, Any]]:
    """Statement line matching progress per bank account."""
    health = query_dicts(
        conn,
        """
        SELECT a.code AS account_code, a.name,
               COUNT(DISTINCT s.id) AS statements,
               COUNT(l.id) AS lines,
               COALESCE(SUM(l.status = 'matched'), 0) AS matched,
               COALESCE(SUM(l.status = 'unmatched'), 0) AS unmatched,
               COALESCE(SUM(CASE WHEN l.status = 'unmatched'
                                 THEN l.amount_cents ELSE 0 END), 0)
                   AS unmatched_cents
        FROM bank_accounts a
        LEFT JOIN bank_statements s ON s.bank_account_id = a.id
        LEFT JOIN bank_lines l ON l.statement_id = s.id
        WHERE a.active = 1
        GROUP BY a.code, a.name ORDER BY unmatched DESC, a.code
        """,
    )
    for account in health:
        account["matched_bp"] = share_bp(int(account["matched"]), int(account["lines"]))
    return health


def account_activity(conn: Conn, *, since: str, until: str) -> list[dict[str, Any]]:
    """Posted journal debit and credit totals per account."""
    account_activity_rows = query_dicts(
        conn,
        """
        SELECT a.code, a.name, a.kind, COUNT(l.id) AS lines,
               COALESCE(SUM(l.debit_cents), 0) AS debit_cents,
               COALESCE(SUM(l.credit_cents), 0) AS credit_cents
        FROM accounts a
        LEFT JOIN (
            SELECT l.account_id, l.debit_cents, l.credit_cents, l.id
            FROM journal_lines l
            JOIN journal_entries e ON e.id = l.entry_id
            WHERE e.status = 'posted' AND e.entry_on BETWEEN ? AND ?
        ) l ON l.account_id = a.id
        WHERE a.active = 1
        GROUP BY a.code, a.name, a.kind
        ORDER BY debit_cents + credit_cents DESC, a.code
        """,
        window(since, until),
    )
    for account in account_activity_rows:
        account["net_cents"] = int(account["debit_cents"]) - int(account["credit_cents"])
    return account_activity_rows


def payment_mix(conn: Conn, *, since: str, until: str) -> list[dict[str, Any]]:
    """Cash received and paid out per payment method."""
    payment_mix_rows = query_dicts(
        conn,
        """
        SELECT method, COUNT(*) AS payments,
               SUM(CASE WHEN kind = 'invoice' THEN amount_cents ELSE 0 END)
                   AS received_cents,
               SUM(CASE WHEN kind = 'bill' THEN amount_cents ELSE 0 END)
                   AS paid_cents
        FROM payments
        WHERE paid_on BETWEEN ? AND ?
        GROUP BY method ORDER BY received_cents + paid_cents DESC, method
        """,
        window(since, until),
    )
    for method_row in payment_mix_rows:
        method_row["net_cents"] = int(method_row["received_cents"]) - int(method_row["paid_cents"])
    return payment_mix_rows
