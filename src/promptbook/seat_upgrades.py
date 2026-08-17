"""Ticket seat upgrades: better seats, fee recorded.

An upgrade names both sections and its fee; reversing it
keeps the record so box office takings reconcile against
the fees actually charged.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from promptbook.analytics_common import count_status, share_bp
from promptbook.errors import conflict, validation
from promptbook.family import Family, TimestampedRecord
from promptbook.store import Conn, Stamp, query_dicts
from promptbook.ticketing import get_sale
from promptbook.timeutil import parse_date

UPGRADE_STATUSES = ("applied", "reversed")


@dataclass(frozen=True)
class SeatUpgrade(TimestampedRecord):
    sale_id: int
    upgraded_on: str
    from_section: str
    to_section: str
    fee_cents: int
    status: str
    notes: str


_UPGRADES = Family("ticket_seat_upgrades", SeatUpgrade, "seat_upgrade")
get_seat_upgrade = _UPGRADES.get
list_seat_upgrades = _UPGRADES.child_lister(
    get_sale, "sale_id", "upgraded_on", status_choices=UPGRADE_STATUSES
)


def upgrade_seats(
    conn: Conn,
    sale_id: int,
    *,
    actor: str,
    upgraded_on: str,
    from_section: str,
    to_section: str,
    fee_cents: int = 0,
    now: Stamp = None,
) -> SeatUpgrade:
    """Move a sale to a better section for a fee."""
    sale = get_sale(conn, sale_id)
    if not from_section.strip() or not to_section.strip():
        raise validation("upgrade_sections", "both sections are required")
    if from_section.strip() == to_section.strip():
        raise conflict("upgrade_same", "upgrade needs a different section")
    if fee_cents < 0:
        raise validation("upgrade_fee", "fee cannot be negative")
    return _UPGRADES.create(
        conn,
        {
            "sale_id": sale.id,
            "upgraded_on": parse_date("upgraded_on", upgraded_on).isoformat(),
            "from_section": from_section.strip(),
            "to_section": to_section.strip(),
            "fee_cents": fee_cents,
            "status": "applied",
        },
        actor,
        now,
    )


def reverse_seat_upgrade(
    conn: Conn, upgrade_id: int, *, actor: str, now: Stamp = None
) -> SeatUpgrade:
    """Reverse a seat upgrade, keeping its record."""
    upgrade = get_seat_upgrade(conn, upgrade_id)
    if upgrade.status != "applied":
        raise conflict("upgrade_reversed", "seat upgrade already reversed")
    return _UPGRADES.update(conn, upgrade_id, {"status": "reversed"}, actor, now)


def seat_upgrade_summary(conn: Conn) -> dict[str, Any]:
    """Upgrade fees kept against upgrades reversed."""
    upgrade_rows = query_dicts(
        conn,
        "SELECT fee_cents, status, to_section FROM ticket_seat_upgrades",
        (),
    )
    applied = [row for row in upgrade_rows if row["status"] == "applied"]
    return {
        "upgrades": len(upgrade_rows),
        "applied": len(applied),
        "reversed": count_status(upgrade_rows, "reversed"),
        "fees_kept_cents": sum(int(row["fee_cents"]) for row in applied),
        "sections": sorted({str(row["to_section"]) for row in applied}),
        "applied_bp": share_bp(len(applied), len(upgrade_rows)),
    }
