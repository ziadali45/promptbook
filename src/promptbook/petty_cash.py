"""Petty cash: small production spending with receipts.

The tin leaks through unrecorded small buys, so every
entry carries its category, who spent it, and whether
a receipt backs it. Unreceipted share is the control
number finance watches.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from promptbook.analytics_common import count_status
from promptbook.errors import validation
from promptbook.family import Family, TimestampedRecord
from promptbook.productions import get_production
from promptbook.store import Conn, Stamp, query_dicts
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
        },
        actor,
        now,
    )


def petty_cash_summary(conn: Conn, production_id: int) -> dict[str, Any]:
    """Petty-cash totals and receipt coverage by production."""
    petty_rows = query_dicts(
        conn,
        """
        SELECT category, amount_cents, receipt_ref, status
        FROM petty_cash_entries
        WHERE production_id = ?
        """,
        (production_id,),
    )
    total = sum(int(row["amount_cents"]) for row in petty_rows)
    unreceipted = sum(
        int(row["amount_cents"]) for row in petty_rows if not str(row["receipt_ref"]).strip()
    )
    by_category: dict[str, int] = {}
    for row in petty_rows:
        key = str(row["category"])
        by_category[key] = by_category.get(key, 0) + int(row["amount_cents"])
    top = max(by_category.items(), key=lambda item: item[1], default=("", 0))
    return {
        "production_id": production_id,
        "entries": len(petty_rows),
        "total_cents": total,
        "unreceipted_cents": unreceipted,
        "unreceipted_bp": int(unreceipted * 10000 / total) if total else 0,
        "queried": count_status(petty_rows, "queried"),
        "top_category": top[0],
        "top_category_cents": top[1],
    }
