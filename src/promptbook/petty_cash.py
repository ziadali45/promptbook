"""Petty cash: small production spending with receipts.

The tin leaks through unrecorded small buys, so every
entry carries its category, who spent it, and whether
a receipt backs it. Unreceipted share is the control
number finance watches.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from promptbook.errors import validation
from promptbook.family import Family, TimestampedRecord
from promptbook.productions import get_production
from promptbook.store import Conn, Stamp
from promptbook.timeutil import parse_date
from promptbook.validation import clean_value

STATUSES = ("recorded", "reconciled", "queried")


@dataclass(frozen=True)
class PettyCashEntry(TimestampedRecord):
    production_id: int
    spent_on: str
    category: str
    amount_cents: int
    receipt_ref: str
    spent_by: str
    status: str
    notes: str


_ENTRIES = Family("petty_cash_entries", PettyCashEntry, "petty_cash_entry")
get_petty_cash = _ENTRIES.get
list_petty_cash = _ENTRIES.child_lister(
    get_production, "production_id", "spent_on", status_choices=STATUSES
)

_MONEY = ("money_cents", (1, 2_000_000_000, True))


def record_petty_cash(
    conn: Conn,
    production_id: int,
    *,
    actor: str,
    spent_on: str,
    amount_cents: Any,
    category: str = "general",
    receipt_ref: str = "",
    spent_by: str = "",
    now: Stamp = None,
) -> PettyCashEntry:
    """Record one petty-cash spend against a production."""
    get_production(conn, production_id)
    if not category.strip():
        raise validation("petty_cash_category", "category must not be empty")
    return _ENTRIES.create(
        conn,
        {
            "production_id": production_id,
            "spent_on": parse_date("spent_on", spent_on).isoformat(),
            "category": category.strip().lower(),
            "amount_cents": int(clean_value("amount_cents", amount_cents, _MONEY)),
            "receipt_ref": receipt_ref.strip(),
            "spent_by": spent_by.strip() or actor,
            "status": "recorded",
            "notes": "",
        },
        actor,
        now,
    )
