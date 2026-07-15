"""Box office discrepancies: till differences, explained.

A discrepancy exists only when counted differs from
expected; explaining it needs a named person, and open
discrepancies stay on the finance handover until closed.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from promptbook.analytics_common import count_status, share_bp
from promptbook.errors import conflict, validation
from promptbook.family import Family, TimestampedRecord
from promptbook.performances import get_performance
from promptbook.store import Conn, Stamp, query_dicts
from promptbook.timeutil import parse_date

DISCREPANCY_STATUSES = ("open", "explained", "written_off")


@dataclass(frozen=True)
class Discrepancy(TimestampedRecord):
    performance_id: int
    reported_on: str
    expected_cents: int
    counted_cents: int
    explained_by: str
    status: str
    notes: str


_DISCREPANCIES = Family(
    "box_office_discrepancies", Discrepancy, "box_office_discrepancy"
)
