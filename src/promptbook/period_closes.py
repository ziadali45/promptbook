"""Ledger period closes: locking a month against posting."""

from __future__ import annotations

import re
from dataclasses import dataclass

from promptbook.family import Family, TimestampedRecord
from promptbook.store import Conn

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
