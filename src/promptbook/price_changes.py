"""Ticket price changes: dynamic pricing with a paper trail.

Applying a change updates the ticket type and records the
old and new prices in one transaction; reverting restores
the old price and marks the change, never deletes it.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from promptbook.analytics_common import share_bp
from promptbook.errors import conflict, validation
from promptbook.family import Family, TimestampedRecord
from promptbook.store import Conn, Stamp, mutation, query_dicts, update_row
from promptbook.ticketing import get_ticket_type
from promptbook.timeutil import parse_date

PRICE_REASONS = ("dynamic", "concession", "correction", "promotion")
PRICE_STATUSES = ("applied", "reverted")


@dataclass(frozen=True)
class PriceChange(TimestampedRecord):
    ticket_type_id: int
    changed_on: str
    old_price_cents: int
    new_price_cents: int
    reason: str
    status: str
    notes: str


_CHANGES = Family("ticket_price_changes", PriceChange, "price_change")
get_price_change = _CHANGES.get
list_price_changes = _CHANGES.child_lister(
    get_ticket_type, "ticket_type_id", "changed_on", status_choices=PRICE_STATUSES
)


def change_ticket_price(
    conn: Conn,
    ticket_type_id: int,
    *,
    actor: str,
    changed_on: str,
    new_price_cents: int,
    reason: str = "dynamic",
    now: Stamp = None,
) -> PriceChange:
    """Apply a new price and record the change atomically."""
    ticket_type = get_ticket_type(conn, ticket_type_id)
    if reason not in PRICE_REASONS:
        raise validation("price_reason", "unknown price change reason")
    if new_price_cents < 0:
        raise validation("price_negative", "price cannot be negative")
    if new_price_cents == ticket_type.price_cents:
        raise conflict("price_unchanged", "new price equals current price")
    with mutation(conn, actor, now):
        update_row(
            conn, "ticket_types", ticket_type.id, {"price_cents": new_price_cents}
        )
        return _CHANGES.create(
            conn,
            {
                "ticket_type_id": ticket_type.id,
                "changed_on": parse_date("changed_on", changed_on).isoformat(),
                "old_price_cents": ticket_type.price_cents,
                "new_price_cents": new_price_cents,
                "reason": reason,
                "status": "applied",
            },
            actor,
            now,
        )


def revert_price_change(
    conn: Conn, change_id: int, *, actor: str, now: Stamp = None
) -> PriceChange:
    """Restore the old price and mark the change reverted."""
    change = get_price_change(conn, change_id)
    if change.status != "applied":
        raise conflict("price_reverted", "price change already reverted")
    with mutation(conn, actor, now):
        update_row(
            conn,
            "ticket_types",
            change.ticket_type_id,
            {"price_cents": change.old_price_cents},
        )
        return _CHANGES.update(conn, change_id, {"status": "reverted"}, actor, now)


def price_change_summary(conn: Conn) -> dict[str, Any]:
    """Price movement across all ticket types."""
    price_rows = query_dicts(
        conn,
        "SELECT status, old_price_cents, new_price_cents"
        " FROM ticket_price_changes",
        (),
    )
    applied = [row for row in price_rows if row["status"] == "applied"]
    rises = sum(
        1 for row in applied if int(row["new_price_cents"]) > int(row["old_price_cents"])
    )
    return {
        "changes": len(price_rows),
        "applied": len(applied),
        "rises": rises,
        "falls": len(applied) - rises,
        "net_movement_cents": sum(
            int(row["new_price_cents"]) - int(row["old_price_cents"])
            for row in applied
        ),
        "rise_share_bp": share_bp(rises, len(applied)),
    }
