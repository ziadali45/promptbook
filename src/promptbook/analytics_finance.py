"""Finance analytics: receivables, payables, grants, donations."""

from __future__ import annotations

from typing import Any

from promptbook.analytics_common import (
    as_of_date,
    share_bp,
    window,
    with_share,
)
from promptbook.store import Conn, query_dicts


def receivables_by_customer(conn: Conn, *, as_of: str) -> list[dict[str, Any]]:
    """Outstanding invoice balance and overdue share per customer."""
    receivable_day = as_of_date(as_of)
    receivables = query_dicts(
        conn,
        """
        SELECT customer, COUNT(*) AS invoices,
               SUM(amount_cents - paid_cents) AS outstanding_cents,
               SUM(CASE WHEN due_on < ? THEN amount_cents - paid_cents
                        ELSE 0 END) AS overdue_cents,
               MIN(due_on) AS earliest_due
        FROM invoices
        WHERE status IN ('sent', 'part_paid')
        GROUP BY customer
        ORDER BY outstanding_cents DESC, customer
        """,
        (receivable_day,),
    )
    return with_share(receivables, "overdue_bp", "overdue_cents", "outstanding_cents")


def payables_by_supplier(conn: Conn, *, as_of: str) -> list[dict[str, Any]]:
    """Outstanding bill balance and overdue share per supplier."""
    payable_day = as_of_date(as_of)
    payables = query_dicts(
        conn,
        """
        SELECT supplier, COUNT(*) AS bills,
               SUM(amount_cents - paid_cents) AS outstanding_cents,
               SUM(CASE WHEN due_on < ? THEN amount_cents - paid_cents
                        ELSE 0 END) AS overdue_cents,
               SUM(status = 'disputed') AS disputed_bills
        FROM bills
        WHERE status IN ('approved', 'part_paid', 'disputed')
        GROUP BY supplier ORDER BY outstanding_cents DESC, supplier
        """,
        (payable_day,),
    )
    return with_share(payables, "overdue_bp", "overdue_cents", "outstanding_cents")


def grant_pipeline(conn: Conn) -> list[dict[str, Any]]:
    """Grant value and cash received per pipeline status."""
    pipeline = query_dicts(
        conn,
        """
        SELECT status, COUNT(*) AS grants,
               SUM(amount_cents) AS awarded_cents,
               SUM(received_cents) AS received_cents,
               SUM(restricted) AS restricted_grants
        FROM grants GROUP BY status ORDER BY awarded_cents DESC, status
        """,
    )
    for stage in pipeline:
        stage["received_bp"] = share_bp(int(stage["received_cents"]), int(stage["awarded_cents"]))
        stage["outstanding_cents"] = int(stage["awarded_cents"]) - int(stage["received_cents"])
    return pipeline


def donations_by_campaign(conn: Conn, *, since: str, until: str) -> list[dict[str, Any]]:
    """Received donation value and donor reach per campaign label."""
    campaigns = query_dicts(
        conn,
        """
        SELECT campaign, COUNT(*) AS donations,
               COUNT(DISTINCT donor_id) AS donors,
               SUM(amount_cents) AS received_cents,
               MAX(amount_cents) AS largest_cents
        FROM donations
        WHERE status = 'received' AND donated_on BETWEEN ? AND ?
        GROUP BY campaign ORDER BY received_cents DESC, campaign
        """,
        window(since, until),
    )
    for campaign in campaigns:
        gift_count = int(campaign["donations"]) or 1
        campaign["average_cents"] = int(campaign["received_cents"]) // gift_count
    return campaigns


def journal_activity(conn: Conn, *, since: str, until: str) -> list[dict[str, Any]]:
    """Journal entry volume and posted value per status in a window."""
    journal_activity_rows = query_dicts(
        conn,
        """
        SELECT e.status, COUNT(DISTINCT e.id) AS entries,
               COUNT(l.id) AS lines,
               COALESCE(SUM(l.debit_cents), 0) AS debit_cents,
               COALESCE(SUM(l.credit_cents), 0) AS credit_cents
        FROM journal_entries e
        LEFT JOIN journal_lines l ON l.entry_id = e.id
        WHERE e.entry_on BETWEEN ? AND ?
        GROUP BY e.status ORDER BY entries DESC, e.status
        """,
        window(since, until),
    )
    for bucket in journal_activity_rows:
        bucket["balanced"] = int(bucket["debit_cents"]) == int(bucket["credit_cents"])
    return journal_activity_rows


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
        method_row["net_cents"] = int(method_row["received_cents"]) - int(
            method_row["paid_cents"]
        )
    return payment_mix_rows


def period_comparison(
    conn: Conn, *, since: str, until: str, prior_since: str, prior_until: str
) -> dict[str, Any]:
    """Ticket, donation, and invoice totals for two periods compared."""
    current = window(since, until)
    prior = window(prior_since, prior_until)

    def totals(span: tuple[str, str]) -> dict[str, int]:
        period_rows = query_dicts(
            conn,
            """
            SELECT
              (SELECT COALESCE(SUM(total_cents), 0) FROM ticket_sales
               WHERE status = 'confirmed' AND sold_on BETWEEN ? AND ?)
                  AS tickets_cents,
              (SELECT COALESCE(SUM(amount_cents), 0) FROM donations
               WHERE status = 'received' AND donated_on BETWEEN ? AND ?)
                  AS donations_cents,
              (SELECT COALESCE(SUM(amount_cents), 0) FROM invoices
               WHERE issued_on BETWEEN ? AND ? AND status != 'cancelled')
                  AS invoiced_cents
            """,
            (*span, *span, *span),
        )
        return {key: int(value) for key, value in period_rows[0].items()}

    now, before = totals(current), totals(prior)
    return {
        "current": now,
        "prior": before,
        "delta_cents": {key: now[key] - before[key] for key in now},
        "delta_bp": {key: share_bp(now[key] - before[key], before[key]) for key in now},
    }
