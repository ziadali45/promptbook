"""Understudy swaps: who actually plays a role tonight.

A swap records the covering performer for one performance
so the cast board, programme insert, and royalty cast list
all agree; unannounced swaps are flagged for front of house.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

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
