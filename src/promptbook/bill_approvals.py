"""Bill approvals: a named approver before money leaves.

Approval snapshots the bill amount at decision time; the
approver cannot be the actor who recorded the bill, and
rejection keeps the bill out of the payment run.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from promptbook.analytics_common import share_bp
from promptbook.errors import conflict, validation
from promptbook.family import Family, TimestampedRecord
from promptbook.invoices import get_bill
from promptbook.store import Conn, Stamp, query_dicts
from promptbook.timeutil import parse_date

APPROVAL_STATUSES = ("approved", "rejected")


@dataclass(frozen=True)
class BillApproval(TimestampedRecord):
    bill_id: int
    approver: str
    decided_on: str
    amount_cents: int
    status: str
    notes: str


_APPROVALS = Family("bill_approvals", BillApproval, "bill_approval")
get_bill_approval = _APPROVALS.get
list_bill_approvals = _APPROVALS.child_lister(
    get_bill, "bill_id", "decided_on", status_choices=APPROVAL_STATUSES
