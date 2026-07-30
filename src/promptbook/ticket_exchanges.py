"""Ticket exchanges: moving a sale to another performance.

The original sale is marked exchanged and the register
keeps the from/to performances, seats, and fee so the
box office can explain the movement at reconciliation.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from promptbook.analytics_common import count_status
from promptbook.errors import conflict
from promptbook.family import Family, TimestampedRecord
from promptbook.performances import get_performance
from promptbook.store import Conn, Stamp, mutation, query_dicts
from promptbook.ticketing import get_sale
from promptbook.timeutil import parse_date
from promptbook.validation import clean_value

STATUSES = ("completed", "reversed")


@dataclass(frozen=True)
class TicketExchange(TimestampedRecord):
    sale_id: int
    from_performance_id: int
    to_performance_id: int
    seats: int
    fee_cents: int
    exchanged_on: str
    status: str
    notes: str


_EXCHANGES = Family("ticket_exchanges", TicketExchange, "ticket_exchange")
get_ticket_exchange = _EXCHANGES.get
list_ticket_exchanges = _EXCHANGES.child_lister(
    get_sale, "sale_id", "exchanged_on", status_choices=STATUSES
)

_MONEY = ("money_cents", (0, 2_000_000_000, True))


def exchange_tickets(
    conn: Conn,
    sale_id: int,
    to_performance_id: int,
    *,
    actor: str,
    exchanged_on: str,
    fee_cents: Any = 0,
    now: Stamp = None,
) -> TicketExchange:
    """Exchange a confirmed sale to another performance."""
    sale = get_sale(conn, sale_id)
    get_performance(conn, to_performance_id)
    if sale.status != "confirmed":
        raise conflict("sale_not_confirmed", "only a confirmed sale can be exchanged")
    if to_performance_id == sale.performance_id:
        raise conflict("exchange_same_performance", "exchange target is the same show")
    with mutation(conn, actor, now):
        conn.execute(
            "UPDATE ticket_sales SET status = 'exchanged' WHERE id = ?",
            (sale_id,),
        )
        return _EXCHANGES.create(
            conn,
            {
                "sale_id": sale_id,
                "from_performance_id": sale.performance_id,
                "to_performance_id": to_performance_id,
                "seats": sale.quantity,
                "fee_cents": int(clean_value("fee_cents", fee_cents, _MONEY)),
                "exchanged_on": parse_date("exchanged_on", exchanged_on).isoformat(),
                "status": "completed",
            },
            actor,
            now,
        )


def exchange_summary(conn: Conn, production_id: int) -> dict[str, Any]:
    """Exchanges out of a production, seats, and fees taken."""
    rows = query_dicts(
        conn,
        """
        SELECT exchanges.seats, exchanges.fee_cents, exchanges.status
        FROM ticket_exchanges AS exchanges
        JOIN performances
          ON performances.id = exchanges.from_performance_id
        WHERE performances.production_id = ?
        """,
        (production_id,),
    )
    completed = [row for row in rows if row["status"] == "completed"]
    return {
        "production_id": production_id,
        "exchanges": len(completed),
        "seats": sum(int(row["seats"]) for row in completed),
        "fees_cents": sum(int(row["fee_cents"]) for row in completed),
        "average_fee_cents": (
            int(sum(int(row["fee_cents"]) for row in completed) / len(completed))
            if completed
            else 0
        ),
        "reversed": count_status(rows, "reversed"),
    }
