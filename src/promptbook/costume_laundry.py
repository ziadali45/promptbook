"""Costume laundry: cleaning runs between performances.

A costume sent out is unavailable until it returns;
the register tracks turnaround and cleaning cost so
wardrobe can plan around the laundry, not discover it.
"""

from __future__ import annotations

from dataclasses import dataclass

from promptbook.costumes import get_costume
from promptbook.family import Family, TimestampedRecord

STATUSES = ("sent", "returned", "lost")


@dataclass(frozen=True)
class CostumeLaundry(TimestampedRecord):
    costume_id: int
    sent_on: str
    returned_on: str | None
    cost_cents: int
    cleaner: str
    status: str
    notes: str


_RUNS = Family("costume_laundry", CostumeLaundry, "costume_laundry")
get_laundry_run = _RUNS.get
list_laundry_runs = _RUNS.child_lister(
    get_costume, "costume_id", "sent_on", status_choices=STATUSES
)
