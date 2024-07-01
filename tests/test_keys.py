"""Access keys and key loans."""

from __future__ import annotations

import sqlite3

from conftest import act, raises_code
from promptbook.keys import (
    create_key,
    issue_key,
    keys_out,
    list_loans,
    overdue_loans,
    set_loan_status,
)


def test_issue_and_return_key(db: sqlite3.Connection) -> None:
    stage_door = act(create_key, db, code="KEY-SD", label="Stage door", venue="Grand", copies=1)
    loan = act(
        issue_key,
        db,
        stage_door.id,
        holder="Sam",
        issued_on="2027-03-01",
        due_on="2027-03-10",
    )
    assert loan.status == "out"
    with raises_code("key_none_available"):
        act(issue_key, db, stage_door.id, holder="Pat", issued_on="2027-03-02")
    overdue = overdue_loans(db, as_of="2027-03-15")
    assert overdue[0]["holder"] == "Sam"
    assert overdue[0]["days_overdue"] == 5
    with raises_code("key_return_date_required"):
        act(set_loan_status, db, loan.id, status="returned")
    back = act(set_loan_status, db, loan.id, status="returned", returned_on="2027-03-16")
    assert back.returned_on == "2027-03-16"
    assert keys_out(db)[0]["copies_out"] == 0
    assert len(list_loans(db, stage_door.id).items) == 1
