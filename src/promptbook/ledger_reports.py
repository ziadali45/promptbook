"""Ledger activity reports.

Split from the finance analytics so journal volume sits
beside the journal rules it summarises.
"""

from __future__ import annotations

from typing import Any

from promptbook.analytics_common import window
from promptbook.errors import conflict
from promptbook.store import Conn, query_dicts
from promptbook.timeutil import parse_date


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


def dormant_accounts(conn: Conn, *, as_of: str, quiet_days: int = 180) -> list[dict[str, Any]]:
    """Active accounts with no posted lines for a while.

    Dormant accounts are chart-of-accounts clutter and,
    occasionally, where a forgotten balance hides; the
    last activity date is reported so the reviewer can
    tell never-used from merely quiet.
    """
    reference = parse_date("as_of", as_of)
    if quiet_days <= 0:
        raise conflict("quiet_days_required", "quiet_days must be positive")
    ledger_rows = query_dicts(
        conn,
        """
        SELECT a.id AS account_id, a.code, a.name, a.kind,
               MAX(e.entry_on) AS last_entry_on,
               COUNT(l.id) AS posted_lines
        FROM accounts a
        LEFT JOIN journal_lines l ON l.account_id = a.id
        LEFT JOIN journal_entries e
          ON e.id = l.entry_id AND e.status IN ('posted', 'reversed')
        WHERE a.active = 1
        GROUP BY a.id
        ORDER BY a.code
        """,
    )
    dormant = []
    for row in ledger_rows:
        last = row["last_entry_on"]
        if last is None:
            row["quiet_days"] = None
            dormant.append(row)
            continue
        idle = (reference - parse_date("entry_on", str(last))).days
        if idle >= quiet_days:
            row["quiet_days"] = idle
            dormant.append(row)
    return dormant


def search_entries(conn: Conn, *, text: str) -> list[dict[str, Any]]:
    """Journal entries whose memo contains the search text.

    LIKE wildcards in the needle are escaped, so a memo
    search for a literal percent sign stays literal.
    """
    needle = text.strip()
    if not needle:
        raise conflict("search_text_required", "search text is required")
    escaped = needle.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
    return query_dicts(
        conn,
        """
        SELECT id AS entry_id, entry_on, memo, status, production_id
        FROM journal_entries
        WHERE memo LIKE '%' || ? || '%' ESCAPE '\\'
        ORDER BY entry_on, id
        """,
        (escaped,),
    )


def account_kind_totals(conn: Conn) -> list[dict[str, Any]]:
    """Posted debit and credit totals per account kind.

    The trial balance by kind is the quickest sanity
    check that income, expense, asset, and liability
    postings are landing in the right families.
    """
    ledger_rows = query_dicts(
        conn,
        """
        SELECT a.kind,
               COUNT(DISTINCT a.id) AS accounts,
               COALESCE(SUM(CASE WHEN e.id IS NOT NULL
                                 THEN l.debit_cents END), 0) AS debit_cents,
               COALESCE(SUM(CASE WHEN e.id IS NOT NULL
                                 THEN l.credit_cents END), 0) AS credit_cents
        FROM accounts a
        LEFT JOIN journal_lines l ON l.account_id = a.id
        LEFT JOIN journal_entries e
          ON e.id = l.entry_id AND e.status IN ('posted', 'reversed')
        WHERE a.active = 1
        GROUP BY a.kind
        ORDER BY a.kind
        """,
    )
    for row in ledger_rows:
        row["net_cents"] = int(row["debit_cents"]) - int(row["credit_cents"])
    return ledger_rows


def posting_weekday_pattern(conn: Conn) -> list[dict[str, Any]]:
    """Posted journal entries by weekday of entry date.

    Weekend postings usually mean someone is catching
    up unpaid; the pattern is a workload signal as much
    as a finance one.
    """
    ledger_rows = query_dicts(
        conn,
        """
        SELECT entry_on FROM journal_entries
        WHERE status IN ('posted', 'reversed')
        """,
    )
    names = ("Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday")
    counts = [0] * 7
    for row in ledger_rows:
        counts[parse_date("entry_on", str(row["entry_on"])).weekday()] += 1
    total = sum(counts)
    return [
        {
            "weekday": names[index],
            "entries": counts[index],
            "share_bp": int(counts[index] * 10000 / total) if total else 0,
            "weekend": index >= 5,
        }
        for index in range(7)
    ]
