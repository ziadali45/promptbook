"""Archive boxes and loans."""

from __future__ import annotations

import sqlite3

from conftest import act, make_production, raises_code
from promptbook.archive import (
    ArchiveBox,
    list_boxes,
    list_loans,
    loan_box,
    pack_box,
    return_loan,
    set_box_status,
    set_loan_status,
)


def _prompt_box(conn: sqlite3.Connection) -> ArchiveBox:
    hamlet = make_production(conn)
    return act(
        pack_box,
        conn,
        code="ARC-HAMLET-1",
        production_id=hamlet.id,
        label="Hamlet prompt copies",
        location="Store A",
        item_count=24,
    )


def test_box_sealing_and_loan_return(db: sqlite3.Connection) -> None:
    prompt_box = _prompt_box(db)
    sealed = act(set_box_status, db, prompt_box.id, status="sealed")
    assert sealed.sealed
    loan = act(
        loan_box,
        db,
        prompt_box.id,
        borrower="Researcher One",
        loaned_on="2027-04-01",
        due_on="2027-05-01",
    )
    assert loan.open_loan
    with raises_code("archive_box_on_loan"):
        act(set_box_status, db, prompt_box.id, status="disposed")
    with raises_code("archive_return_via_return"):
        act(set_loan_status, db, loan.id, status="returned")
    returned = act(return_loan, db, loan.id, returned_on="2027-04-20")
    assert returned.status == "returned"
    assert returned.returned_on == "2027-04-20"
    assert list_loans(db, prompt_box.id, status="returned").total == 1
    assert list_boxes(db, status="sealed").total == 1
