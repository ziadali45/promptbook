"""Ledger activity reports.

Split from the finance analytics so journal volume sits
beside the journal rules it summarises.
"""

from __future__ import annotations

from typing import Any

from promptbook.analytics_common import window
from promptbook.store import Conn, query_dicts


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


def entries_by_month(conn: Conn) -> list[dict[str, Any]]:
    """Posted volume and draft backlog per ledger month.

    The draft count is the close-readiness signal: a
    month with drafts cannot close, however old it is.
    """
    return query_dicts(
        conn,
        """
        SELECT substr(e.entry_on, 1, 7) AS month,
               COUNT(DISTINCT CASE WHEN e.status = 'posted' THEN e.id END)
                   AS posted_entries,
               COUNT(DISTINCT CASE WHEN e.status = 'draft' THEN e.id END)
                   AS draft_entries,
               COALESCE(SUM(CASE WHEN e.status = 'posted'
                                 THEN l.debit_cents END), 0) AS posted_cents
        FROM journal_entries e
        LEFT JOIN journal_lines l ON l.entry_id = e.id
        GROUP BY month
        ORDER BY month
        """,
    )
