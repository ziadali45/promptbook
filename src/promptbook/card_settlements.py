"""Card settlements: card takings reaching the bank.

Gross card sales, processor fees, and the net that
actually lands. Fee rate drift is invisible until the
settlements are lined up against gross.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from promptbook.analytics_common import count_status
from promptbook.errors import conflict
from promptbook.family import Family, TimestampedRecord
from promptbook.performances import get_performance
from promptbook.store import Conn, Stamp, query_dicts
from promptbook.timeutil import parse_date
from promptbook.validation import clean_value

STATUSES = ("settled", "cleared", "queried")


@dataclass(frozen=True)
class CardSettlement(TimestampedRecord):
    performance_id: int
    gross_cents: int
    fees_cents: int
    net_cents: int
    settled_on: str
    reference: str
    status: str
    notes: str


_SETTLEMENTS = Family("card_settlements", CardSettlement, "card_settlement")
get_card_settlement = _SETTLEMENTS.get
list_card_settlements = _SETTLEMENTS.child_lister(
    get_performance, "performance_id", "settled_on", status_choices=STATUSES
)

_MONEY = ("money_cents", (0, 2_000_000_000, True))


def _cents(field: str, value: Any) -> int:
    return int(clean_value(field, value, _MONEY))


def record_card_settlement(
    conn: Conn,
    performance_id: int,
    *,
    actor: str,
    gross_cents: Any,
    fees_cents: Any,
    settled_on: str,
    reference: str = "",
    now: Stamp = None,
) -> CardSettlement:
    """Record one card settlement; net is gross minus fees."""
    get_performance(conn, performance_id)
    gross = _cents("gross_cents", gross_cents)
    fees = _cents("fees_cents", fees_cents)
    if fees > gross:
        raise conflict("card_fees_exceed_gross", "fees cannot exceed gross")
    return _SETTLEMENTS.create(
        conn,
        {
            "performance_id": performance_id,
            "gross_cents": gross,
            "fees_cents": fees,
            "net_cents": gross - fees,
            "settled_on": parse_date("settled_on", settled_on).isoformat(),
            "reference": reference.strip(),
            "status": "settled",
        },
        actor,
        now,
    )


def card_fee_summary(conn: Conn, production_id: int) -> dict[str, Any]:
    """Card gross, fees, and fee rate for a production."""
    card_rows = query_dicts(
        conn,
        """
        SELECT s.gross_cents, s.fees_cents, s.net_cents, s.status
        FROM card_settlements s
        JOIN performances p ON p.id = s.performance_id
        WHERE p.production_id = ?
        """,
        (production_id,),
    )
    gross = sum(int(row["gross_cents"]) for row in card_rows)
    fees = sum(int(row["fees_cents"]) for row in card_rows)
    return {
        "production_id": production_id,
        "settlements": len(card_rows),
        "gross_cents": gross,
        "fees_cents": fees,
        "net_cents": sum(int(row["net_cents"]) for row in card_rows),
        "fee_bp": int(fees * 10000 / gross) if gross else 0,
        "queried": count_status(card_rows, "queried"),
    }
