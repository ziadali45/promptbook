"""Design approvals: area sign-off and missing areas."""

from __future__ import annotations

import sqlite3

from tests.conftest import act, refuses

from promptbook.design_approvals import approve_design, design_approval_summary
from promptbook.productions import Production


def test_design_approval_summary(db: sqlite3.Connection, show: Production) -> None:
    act(
        approve_design,
        db,
        show.id,
        area="set",
        approved_on="2027-01-15",
        budget_cents="5000.00",
    )
    act(
        approve_design,
        db,
        show.id,
        area="lighting",
        approved_on="2027-01-16",
        budget_cents=120000,
    )
    refuses(
        "design_already_approved",
        approve_design,
        db,
        show.id,
        area="set",
        approved_on="2027-01-17",
    )
    summary = design_approval_summary(db, show.id)
    assert summary["approved_areas"] == ["lighting", "set"]
    assert "costume" in summary["missing_areas"]
    assert summary["budget_cents"] == 620000
    assert summary["complete_bp"] == 3333
