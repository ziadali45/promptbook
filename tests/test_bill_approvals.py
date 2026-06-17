"""Bill approvals: segregation of duties and summary."""

from __future__ import annotations

import sqlite3

from tests.conftest import act, refuses

from promptbook.bill_approvals import approve_bill, bill_approval_summary
from promptbook.invoices import create_bill


def test_bill_approval_summary(db: sqlite3.Connection) -> None:
    lumber = act(
        create_bill,
        db,
        supplier="Lumber yard",
        received_on="2027-03-05",
        due_on="2027-04-04",
        amount_cents="250.00",
        category="set",
    )
    refuses(
        "approval_self",
        approve_bill,
        db,
        lumber.id,
        approver="sam",
        decided_on="2027-03-06",
    )
    decision = act(
        approve_bill,
        db,
        lumber.id,
        approver="producer",
        decided_on="2027-03-06",
    )
    assert decision.amount_cents == 25000
    assert decision.status == "approved"
    refuses(
        "approval_decided",
        approve_bill,
        db,
        lumber.id,
        approver="producer",
        decided_on="2027-03-07",
    )
    summary = bill_approval_summary(db)
    assert summary["decisions"] == 1
    assert summary["approved_cents"] == 25000
    assert summary["approvers"] == ["producer"]
    assert summary["approval_bp"] == 10000
