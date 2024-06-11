"""Script submissions and reader reports."""

from __future__ import annotations

import sqlite3

from conftest import act, raises_code
from promptbook.literary import (
    add_report,
    get_submission,
    list_reports,
    log_submission,
    set_submission_status,
)


def test_submission_reading_flow(db: sqlite3.Connection) -> None:
    play = act(
        log_submission,
        db,
        code="SUB-001",
        title="The Long Interval",
        writer="Jo March",
        submitted_on="2027-01-20",
        cast_size=6,
        running_minutes=110,
    )
    assert play.status == "received"
    with raises_code("submission_unread"):
        act(set_submission_status, db, play.id, status="reading")
        act(set_submission_status, db, play.id, status="shortlisted")
    report = act(
        add_report,
        db,
        play.id,
        reader="Sam Reader",
        reported_on="2027-02-01",
        score=82,
        recommendation="develop",
    )
    assert report.score == 82
    assert get_submission(db, play.id).status == "reading"
    shortlisted = act(set_submission_status, db, play.id, status="shortlisted")
    assert shortlisted.status == "shortlisted"
    assert len(list_reports(db, play.id).items) == 1
