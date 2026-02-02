"""Bank deposits: box-office cash reaching the bank.

Counted cash is not banked cash. Each deposit ties a
performance's takings to a bank reference so the gap
between drawer and statement is visible.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from promptbook.family import Family, TimestampedRecord
from promptbook.performances import get_performance
from promptbook.store import Conn, Stamp, query_dicts
from promptbook.timeutil import parse_date
from promptbook.validation import clean_value

STATUSES = ("deposited", "cleared", "queried")


@dataclass(frozen=True)
class BankDeposit(TimestampedRecord):
    performance_id: int
    amount_cents: int
    deposited_on: str
    reference: str
    deposited_by: str
    status: str
    notes: str


_DEPOSITS = Family("bank_deposits", BankDeposit, "bank_deposit")
get_bank_deposit = _DEPOSITS.get
list_bank_deposits = _DEPOSITS.child_lister(
    get_performance, "performance_id", "deposited_on", status_choices=STATUSES
)

_MONEY = ("money_cents", (1, 2_000_000_000, True))


def record_bank_deposit(
    conn: Conn,
    performance_id: int,
    *,
    actor: str,
    amount_cents: Any,
    deposited_on: str,
    reference: str = "",
    deposited_by: str = "",
    now: Stamp = None,
) -> BankDeposit:
    """Record cash banked from one performance."""
    get_performance(conn, performance_id)
    return _DEPOSITS.create(
        conn,
        {
            "performance_id": performance_id,
            "amount_cents": int(clean_value("amount_cents", amount_cents, _MONEY)),
            "deposited_on": parse_date("deposited_on", deposited_on).isoformat(),
            "reference": reference.strip(),
            "deposited_by": deposited_by.strip() or actor,
            "status": "deposited",
            "notes": "",
        },
        actor,
        now,
    )


def unbanked_cash(conn: Conn, production_id: int) -> dict[str, Any]:
    """Counted cash takings not yet matched by deposits.

    The opening float stays in the drawer, so only cash
    takings should reach the bank; a positive gap is
    cash still sitting somewhere it should not.
    """
    rows = query_dicts(
        conn,
        """
        SELECT
          (SELECT COALESCE(SUM(f.cash_takings_cents), 0)
           FROM box_office_floats f
           JOIN performances p ON p.id = f.performance_id
           WHERE p.production_id = ?) AS cash_takings_cents,
          (SELECT COALESCE(SUM(d.amount_cents), 0)
           FROM bank_deposits d
           JOIN performances p ON p.id = d.performance_id
           WHERE p.production_id = ? AND d.status != 'queried')
              AS deposited_cents,
          (SELECT COUNT(*) FROM bank_deposits d
           JOIN performances p ON p.id = d.performance_id
           WHERE p.production_id = ?) AS deposits
        """,
        (production_id, production_id, production_id),
    )
    row = rows[0]
    takings = int(row["cash_takings_cents"])
    deposited = int(row["deposited_cents"])
    return {
        "production_id": production_id,
        "cash_takings_cents": takings,
        "deposited_cents": deposited,
        "unbanked_cents": takings - deposited,
        "banked_bp": int(deposited * 10000 / takings) if takings else 0,
        "deposits": int(row["deposits"]),
    }
