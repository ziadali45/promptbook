"""Archive boxes and loans."""

from __future__ import annotations

import sqlite3

from conftest import CliRunner, act, make_production, raises_code
from promptbook.analytics_archive import archive_coverage_by_production
from promptbook.archive import (
    ArchiveBox,
    boxes_by_location,
    get_box,
    list_boxes,
    list_loans,
    loan_box,
    loans_by_borrower,
    pack_box,
    return_loan,
    set_box_status,
    set_loan_status,
    update_box,
    update_loan,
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


def test_archive_guards_and_reports(db: sqlite3.Connection) -> None:
    empty_box = act(pack_box, db, code="ARC-EMPTY", label="Uncounted box")
    with raises_code("archive_box_empty"):
        act(set_box_status, db, empty_box.id, status="sealed")
    prompt_box = _prompt_box(db)
    act(set_box_status, db, prompt_box.id, status="sealed")
    loan = act(
        loan_box,
        db,
        prompt_box.id,
        borrower="Researcher One",
        loaned_on="2027-04-01",
        due_on="2027-05-01",
    )
    with raises_code("archive_return_before_loan"):
        act(return_loan, db, loan.id, returned_on="2027-03-01")
    act(set_loan_status, db, loan.id, status="lost")
    returned = act(return_loan, db, loan.id, returned_on="2027-06-01")
    assert returned.status == "returned"
    with raises_code("archive_loan_not_open"):
        act(return_loan, db, loan.id, returned_on="2027-06-02")
    renamed = act(update_box, db, prompt_box.id, location="Store B")
    assert renamed.location == "Store B"
    assert get_box(db, prompt_box.id).sealed
    noted = act(update_loan, db, loan.id, notes="found in reading room")
    assert noted.notes == "found in reading room"
    disposed = act(set_box_status, db, empty_box.id, status="disposed")
    assert disposed.status == "disposed"
    with raises_code("archive_box_disposed"):
        act(
            loan_box,
            db,
            empty_box.id,
            borrower="Late Reader",
            loaned_on="2027-07-01",
            due_on="2027-08-01",
        )
    locations = boxes_by_location(db)
    assert locations[0]["location"] == "Store B"
    assert locations[0]["items"] == 24
    borrowers = loans_by_borrower(db)
    assert borrowers[0]["borrower"] == "Researcher One"
    assert borrowers[0]["open_loans"] == 0
    coverage = archive_coverage_by_production(db)
    assert coverage[0]["production_code"] == "PROD-HAMLET"
    assert coverage[0]["sealed_bp"] == 10000


def test_archive_cli_flow(cli: CliRunner) -> None:
    packed = cli.ok(
        "archive-boxes",
        "add",
        "--code",
        "ARC-CLI",
        "--label",
        "CLI box",
        "--location",
        "Store C",
        "--item-count",
        "9",
    )
    box_id = str(packed["id"])
    sealed = cli.ok("archive-boxes", "status", "--id", box_id, "--status", "sealed")
    assert sealed["status"] == "sealed"
    loan = cli.ok(
        "archive-loans",
        "add",
        "--id",
        box_id,
        "--borrower",
        "CLI Reader",
        "--loaned-on",
        "2027-04-01",
        "--due-on",
        "2027-05-01",
    )
    loan_id = str(loan["id"])
    returned = cli.ok("archive-loans", "return", "--id", loan_id, "--returned-on", "2027-04-15")
    assert returned["status"] == "returned"
    locations = cli.ok("archive-boxes", "by-location")
    assert locations["items"][0]["location"] == "Store C"
    borrowers = cli.ok("archive-loans", "by-borrower")
    assert borrowers["items"][0]["open_loans"] == 0
    listed = cli.ok("archive-boxes", "list", "--status", "sealed")
    assert listed["total"] == 1
    coverage = cli.ok("analytics", "archive-coverage")
    assert coverage["items"] == []
