"""Finance analytics: receivables, payables, grants, donations."""

from __future__ import annotations

from typing import Any

from promptbook.analytics_common import as_of_date, share_bp
from promptbook.store import Conn, query_dicts


def receivables_by_customer(conn: Conn, *, as_of: str) -> list[dict[str, Any]]:
    """Outstanding invoice balance and overdue share per customer."""
    day = as_of_date(as_of)
    rows = query_dicts(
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
        (day,),
    )
    for row in rows:
        row["overdue_bp"] = share_bp(int(row["overdue_cents"]), int(row["outstanding_cents"]))
    return rows
