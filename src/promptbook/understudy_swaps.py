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
