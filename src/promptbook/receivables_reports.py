"""Aged debtor and creditor reports.

Split from ``invoices`` so payment recording and the
ageing arithmetic it feeds stay separately readable.
"""

from __future__ import annotations

from typing import Any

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
