"""Health reporting for the healthcheck command.

A healthy Promptbook can open its database, the schema is
at a known migration, and SQLite integrity checks pass.
The report is plain data so the CLI prints it as JSON and
container healthchecks branch on the exit code alone.
"""

from __future__ import annotations

from typing import Any

from promptbook import __version__
from promptbook.migrations import MIGRATIONS
from promptbook.store import Conn, integrity_ok, schema_version
from promptbook.tables import TABLES


def health_report(conn: Conn) -> dict[str, Any]:
    version = schema_version(conn)
    latest = MIGRATIONS[-1][0]
    integrity = integrity_ok(conn)
    counts: dict[str, int] = {}
    if version:
        for table in TABLES:
            row = conn.execute(f"SELECT COUNT(*) FROM {table}").fetchone()
            counts[table] = int(row[0])
    healthy = bool(version) and version <= latest and integrity
    return {
        "status": "ok" if healthy else "unhealthy",
        "version": __version__,
        "schema_version": version,
        "latest_schema": latest,
        "integrity": "ok" if integrity else "failed",
        "records": counts,
    }


def doctor_report(conn: Conn, *, as_of: str) -> dict[str, Any]:
    """Operator diagnostics beyond the healthcheck probe.

    Where health answers "can we serve", doctor answers
    "what needs a human": broken foreign keys, drafts
    ageing in the ledger, invoices past due, waitlist
    offers nobody answered, and performances that start
    soon without going on sale.
    """
    fk_rows = conn.execute("PRAGMA foreign_key_check").fetchall()
    ageing_drafts = conn.execute(
        "SELECT COUNT(*) FROM journal_entries"
        " WHERE status = 'draft' AND entry_on < date(?, '-30 days')",
        (as_of,),
    ).fetchone()
    overdue = conn.execute(
        "SELECT COUNT(*), COALESCE(SUM(amount_cents - paid_cents), 0)"
        " FROM invoices WHERE status IN ('sent', 'part_paid') AND due_on < ?",
        (as_of,),
    ).fetchone()
    stale_offers = conn.execute(
        "SELECT COUNT(*) FROM ticket_waitlist"
        " WHERE status = 'offered' AND offered_on < date(?, '-3 days')",
        (as_of,),
    ).fetchone()
    unsold_soon = conn.execute(
        "SELECT COUNT(*) FROM performances"
        " WHERE status = 'scheduled'"
        " AND performance_on BETWEEN ? AND date(?, '+14 days')",
        (as_of, as_of),
    ).fetchone()
    findings = {
        "foreign_key_violations": len(fk_rows),
        "ageing_journal_drafts": int(ageing_drafts[0]),
        "overdue_invoices": int(overdue[0]),
        "overdue_cents": int(overdue[1]),
        "stale_waitlist_offers": int(stale_offers[0]),
        "performances_not_on_sale_soon": int(unsold_soon[0]),
    }
    attention = sum(1 for key, value in findings.items() if value and key != "overdue_cents")
    return {
        "as_of": as_of,
        "findings": findings,
        "attention_needed": attention,
        "healthy": attention == 0,
    }
