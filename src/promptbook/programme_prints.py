"""Programme prints: paper programmes per performance.

Print run against distribution is the waste number:
overprinting burns money, underprinting leaves the
house without cast lists on the night.
"""

from __future__ import annotations

from dataclasses import dataclass

from promptbook.family import Family, TimestampedRecord
from promptbook.performances import get_performance

STATUSES = ("printed", "distributed", "recycled")


@dataclass(frozen=True)
class ProgrammePrint(TimestampedRecord):
    performance_id: int
    printed_count: int
    distributed_count: int
    unit_cost_cents: int
    printed_on: str
    status: str
    notes: str


_PRINTS = Family("programme_prints", ProgrammePrint, "programme_print")
get_programme_print = _PRINTS.get
list_programme_prints = _PRINTS.child_lister(
    get_performance, "performance_id", "printed_on", status_choices=STATUSES
)
