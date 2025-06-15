"""Aged debtor and creditor reports.

Split from ``invoices`` so payment recording and the
ageing arithmetic it feeds stay separately readable.
"""

from __future__ import annotations

from typing import Any

from promptbook.analytics_common import as_of_date, with_share
from promptbook.store import Conn, query_dicts
from promptbook.timeutil import parse_date


def aged_debtors(conn: Conn, *, as_of: str) -> list[dict[str, Any]]:
    """Outstanding invoices bucketed by days overdue."""
    day = parse_date("as_of", as_of).isoformat()
    return query_dicts(
        conn,
        """
        SELECT code, customer, due_on,
               amount_cents - paid_cents AS outstanding_cents,
               CAST(julianday(?) - julianday(due_on) AS INTEGER)
                   AS days_overdue
        FROM invoices
        WHERE status IN ('sent', 'part_paid')
        ORDER BY due_on, code
        """,
        (day,),
    )


def aged_creditors(conn: Conn, *, as_of: str) -> list[dict[str, Any]]:
    """Outstanding bills bucketed by days overdue."""
    day = parse_date("as_of", as_of).isoformat()
    return query_dicts(
        conn,
        """
        SELECT supplier, category, due_on,
               amount_cents - paid_cents AS outstanding_cents,
               CAST(julianday(?) - julianday(due_on) AS INTEGER)
                   AS days_overdue
        FROM bills
        WHERE status IN ('received', 'approved', 'part_paid')
        ORDER BY due_on, supplier
        """,
        (day,),
    )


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
