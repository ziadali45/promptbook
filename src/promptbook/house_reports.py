"""House reports: what front of house saw on the night.

One report per performance, filed by the house manager:
how many were in, how late the curtain went up, and
what went wrong. The register is the memory a run
otherwise keeps only in anecdotes.
"""

from __future__ import annotations

from dataclasses import dataclass

from promptbook.family import Family, TimestampedRecord
from promptbook.performances import get_performance

STATUSES = ("filed", "amended")


@dataclass(frozen=True)
class HouseReport(TimestampedRecord):
    performance_id: int
    house_count: int
    curtain_delay_minutes: int
    incidents: str
    reported_by: str
    reported_on: str
    status: str
    notes: str


_REPORTS = Family("house_reports", HouseReport, "house_report")
get_house_report = _REPORTS.get
list_house_reports = _REPORTS.child_lister(
    get_performance, "performance_id", "reported_on", status_choices=STATUSES
)

