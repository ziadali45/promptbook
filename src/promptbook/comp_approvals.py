"""Ticket comp approvals: free seats need a second name.

Comps are capped at a tenth of capacity per performance;
the approver cannot be the requester, and pending comps
hold their seats against the cap until decided.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from promptbook.analytics_common import share_bp
from promptbook.errors import conflict, validation
from promptbook.family import Family, TimestampedRecord
from promptbook.performances import get_performance
from promptbook.store import Conn, Stamp, query_dicts

COMP_REASONS = ("press", "sponsor", "company", "access", "goodwill")
COMP_STATUSES = ("pending", "approved", "refused")


@dataclass(frozen=True)
class CompApproval(TimestampedRecord):
    performance_id: int
    requested_by: str
    seats: int
    reason: str
    approved_by: str
    status: str
    notes: str


_COMPS = Family("ticket_comp_approvals", CompApproval, "comp_approval")
get_comp_approval = _COMPS.get
list_comp_approvals = _COMPS.child_lister(
