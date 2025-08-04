"""Ledger period closes: locking a month against posting."""

from __future__ import annotations

import re
from dataclasses import dataclass

from promptbook.errors import conflict
from promptbook.family import Family, TimestampedRecord
from promptbook.store import Conn, Stamp
from promptbook.timeutil import parse_date

_PERIOD = re.compile(r"^\d{4}-(0[1-9]|1[0-2])$")


@dataclass(frozen=True)
class PeriodClose(TimestampedRecord):
    period: str
    closed_by: str
    closed_on: str
    status: str
    notes: str


_CLOSES = Family("period_closes", PeriodClose, "period_close")
get_period_close = _CLOSES.get
list_period_closes = _CLOSES.lister("period", {"status": ("closed", "reopened")}, active=False)


def period_of(entry_on: str) -> str:
    """The YYYY-MM period a journal date falls in."""
    return entry_on[:7]


def period_is_closed(conn: Conn, period: str) -> bool:
    row = conn.execute(
        "SELECT id FROM period_closes WHERE period = ? AND status = 'closed'",
        (period,),
    ).fetchone()
    return row is not None


def close_period(
    conn: Conn,
    *,
    actor: str,
    period: str,
    closed_on: str,
    closed_by: str = "",
    now: Stamp = None,
) -> PeriodClose:
    """Close a ledger month, refusing while drafts remain in it."""
    if not _PERIOD.match(period):
        raise conflict("period_format", "period must be YYYY-MM")
    if period_is_closed(conn, period):
        raise conflict("period_already_closed", "this period is already closed")
    drafts = conn.execute(
        """
        SELECT COUNT(*) FROM journal_entries
        WHERE substr(entry_on, 1, 7) = ? AND status = 'draft'
        """,
        (period,),
    ).fetchone()
    if int(drafts[0]):
        raise conflict("period_has_drafts", "draft entries remain in this period")
    existing = conn.execute("SELECT id FROM period_closes WHERE period = ?", (period,)).fetchone()
    values = {
        "closed_by": closed_by.strip() or actor,
        "closed_on": parse_date("closed_on", closed_on).isoformat(),
        "status": "closed",
    }
    if existing is not None:
        return _CLOSES.update(conn, int(existing[0]), values, actor, now)
    return _CLOSES.create(conn, {"period": period, "notes": "", **values}, actor, now)


def reopen_period(conn: Conn, period: str, *, actor: str, now: Stamp = None) -> PeriodClose:
    """Reopen a closed month for a correcting entry."""
    row = conn.execute(
        "SELECT id FROM period_closes WHERE period = ? AND status = 'closed'",
        (period,),
    ).fetchone()
    if row is None:
        raise conflict("period_not_closed", "this period is not closed")
    return _CLOSES.update(conn, int(row[0]), {"status": "reopened"}, actor, now)
