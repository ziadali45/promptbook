"""Understudy swaps: who actually plays a role tonight.

A swap records the covering performer for one performance
so the cast board, programme insert, and royalty cast list
all agree; unannounced swaps are flagged for front of house.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from promptbook.analytics_common import share_bp
from promptbook.errors import conflict, validation
from promptbook.family import Family, TimestampedRecord
from promptbook.people import get_person
from promptbook.performances import get_performance
from promptbook.roles import get_role
from promptbook.store import Conn, Stamp, query_dicts

SWAP_REASONS = ("illness", "injury", "leave", "scheduled", "emergency")
SWAP_STATUSES = ("confirmed", "stood_down")


@dataclass(frozen=True)
class UnderstudySwap(TimestampedRecord):
    performance_id: int
    role_id: int
    person_id: int
    reason: str
    announced: int
    status: str
    notes: str


_SWAPS = Family("understudy_swaps", UnderstudySwap, "understudy_swap")
get_understudy_swap = _SWAPS.get
list_understudy_swaps = _SWAPS.child_lister(
    get_performance, "performance_id", "id", status_choices=SWAP_STATUSES
)


def confirm_understudy_swap(
    conn: Conn,
    performance_id: int,
    role_id: int,
    person_id: int,
    *,
    actor: str,
    reason: str = "illness",
    announced: bool = False,
    now: Stamp = None,
) -> UnderstudySwap:
    """Confirm a cover for one role at one performance."""
    get_performance(conn, performance_id)
    get_role(conn, role_id)
    cover = get_person(conn, person_id)
    if reason not in SWAP_REASONS:
        raise validation("swap_reason", "unknown swap reason")
    clash = query_dicts(
        conn,
        "SELECT id FROM understudy_swaps WHERE performance_id = ?"
        " AND role_id = ? AND status = 'confirmed'",
        (performance_id, role_id),
    )
    if clash:
        raise conflict("swap_role_covered", "role already has a confirmed cover")
    return _SWAPS.create(
        conn,
        {
            "performance_id": performance_id,
            "role_id": role_id,
            "person_id": cover.id,
            "reason": reason,
            "announced": int(announced),
            "status": "confirmed",
        },
        actor,
        now,
    )


def stand_down_swap(
    conn: Conn, swap_id: int, *, actor: str, now: Stamp = None
) -> UnderstudySwap:
    """Stand a cover down when the principal returns."""
    swap = get_understudy_swap(conn, swap_id)
    if swap.status != "confirmed":
        raise conflict("swap_not_confirmed", "only a confirmed swap can stand down")
    return _SWAPS.update(conn, swap_id, {"status": "stood_down"}, actor, now)


def swap_summary(conn: Conn, performance_id: int) -> dict[str, Any]:
    """Covers by reason and how many were announced."""
    rows = query_dicts(
        conn,
        "SELECT reason, announced, status FROM understudy_swaps"
        " WHERE performance_id = ?",
        (performance_id,),
    )
    live = [row for row in rows if row["status"] == "confirmed"]
    by_reason = {
        reason: sum(1 for row in live if row["reason"] == reason)
        for reason in SWAP_REASONS
    }
    announced = sum(int(row["announced"]) for row in live)
    return {
        "performance_id": performance_id,
        "confirmed_covers": len(live),
        "stood_down": len(rows) - len(live),
        "by_reason": by_reason,
        "announced": announced,
        "unannounced": len(live) - announced,
        "announced_share_bp": share_bp(announced, len(live)),
    }
