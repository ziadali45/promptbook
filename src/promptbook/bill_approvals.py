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
)


def approve_bill(
    conn: Conn,
    bill_id: int,
    *,
    actor: str,
    approver: str,
    decided_on: str,
    approve: bool = True,
    now: Stamp = None,
) -> BillApproval:
    """Record an approval decision for one supplier bill."""
    bill = get_bill(conn, bill_id)
    if not approver.strip():
        raise validation("approval_approver", "approver is required")
    if approver.strip() == actor:
        raise conflict("approval_self", "approver cannot be the recording actor")
    decided = query_dicts(
        conn,
        "SELECT id FROM bill_approvals WHERE bill_id = ?",
        (bill.id,),
    )
    if decided:
        raise conflict("approval_decided", "bill already has a decision")
    return _APPROVALS.create(
        conn,
        {
            "bill_id": bill.id,
            "approver": approver.strip(),
            "decided_on": parse_date("decided_on", decided_on).isoformat(),
            "amount_cents": bill.amount_cents,
            "status": "approved" if approve else "rejected",
        },
        actor,
        now,
    )


def bill_approval_summary(conn: Conn) -> dict[str, Any]:
    """Approval volume and rejection rate across bills."""
    approval_rows = query_dicts(
        conn,
        "SELECT status, amount_cents, approver FROM bill_approvals",
        (),
    )
    approved = [row for row in approval_rows if row["status"] == "approved"]
    return {
        "decisions": len(approval_rows),
        "approved": len(approved),
        "rejected": len(approval_rows) - len(approved),
        "approved_cents": sum(int(row["amount_cents"]) for row in approved),
        "approvers": sorted({str(row["approver"]) for row in approval_rows}),
        "approval_bp": share_bp(len(approved), len(approval_rows)),
    }
