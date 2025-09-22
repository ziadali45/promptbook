"""Ledger activity reports.

Split from the finance analytics so journal volume sits
beside the journal rules it summarises.
"""

from __future__ import annotations

from typing import Any

from promptbook.analytics_common import window
from promptbook.errors import conflict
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


def reversal_chain(conn: Conn, entry_id: int) -> list[dict[str, Any]]:
    """An entry and every reversal that followed it.

    Auditors ask what happened to a posting; the chain
    walks reversal_of links forward from the original
    and reports each step with its status.
    """
    chain: list[dict[str, Any]] = []
    current: int | None = entry_id
    seen: set[int] = set()
    while current is not None and current not in seen:
        seen.add(current)
        row = conn.execute(
            "SELECT id, entry_on, memo, status, reversal_of FROM journal_entries WHERE id = ?",
            (current,),
        ).fetchone()
        if row is None:
            break
        chain.append(
            {
                "entry_id": int(row[0]),
                "entry_on": row[1],
                "memo": row[2],
                "status": row[3],
                "reversal_of": row[4],
            }
        )
        nxt = conn.execute(
            "SELECT id FROM journal_entries WHERE reversal_of = ? ORDER BY id",
            (current,),
        ).fetchone()
        current = int(nxt[0]) if nxt is not None else None
    return chain


def largest_entries(conn: Conn, *, limit: int = 10) -> list[dict[str, Any]]:
    """Largest posted journal entries by debit value."""
    if limit <= 0:
        raise conflict("limit_required", "limit must be positive")
    return query_dicts(
        conn,
        """
        SELECT e.id AS entry_id, e.entry_on, e.memo,
               COALESCE(SUM(l.debit_cents), 0) AS debit_cents,
               COUNT(l.id) AS lines
        FROM journal_entries e
        JOIN journal_lines l ON l.entry_id = e.id
        WHERE e.status IN ('posted', 'reversed')
        GROUP BY e.id, e.entry_on, e.memo
        ORDER BY debit_cents DESC, e.entry_on
        LIMIT ?
        """,
        (limit,),
    )
