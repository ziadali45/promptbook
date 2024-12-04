"""Privacy subject requests and handling steps."""

from __future__ import annotations

import sqlite3

from conftest import act, raises_code
from promptbook.privacy import (
    PrivacyRequest,
    add_step,
    log_request,
    set_request_status,
    set_step_status,
)


def _request(conn: sqlite3.Connection) -> PrivacyRequest:
    return act(
        log_request,
        conn,
        code="PRIV-ACCESS-1",
        subject_name="Pat Patron",
        kind="access",
        owner="Box Office Lead",
        received_on="2027-03-01",
        due_on="2027-03-31",
    )


def test_request_window_and_identity_gate(db: sqlite3.Connection) -> None:
    with raises_code("privacy_due_before_received"):
        act(
            log_request,
            db,
            code="PRIV-BACKWARD",
            subject_name="Pat Patron",
            kind="access",
            received_on="2027-03-10",
            due_on="2027-03-01",
        )
    access_request = _request(db)
    with raises_code("privacy_identity_unverified"):
        act(set_request_status, db, access_request.id, status="in_progress")
    working = act(
        set_request_status,
        db,
        access_request.id,
        status="in_progress",
        identity_verified=True,
    )
    assert working.identity_verified == 1
    assert working.status == "in_progress"


def test_steps_gate_fulfilment(db: sqlite3.Connection) -> None:
    access_request = _request(db)
    act(
        set_request_status,
        db,
        access_request.id,
        status="in_progress",
        identity_verified=True,
    )
    export_step = act(
        add_step,
        db,
        access_request.id,
        label="Export patron record",
        owner="Data Lead",
        due_on="2027-03-15",
    )
    with raises_code("privacy_step_due_after_request"):
        act(add_step, db, access_request.id, label="Too late", due_on="2027-04-01")
    with raises_code("privacy_steps_open"):
        act(
            set_request_status,
            db,
            access_request.id,
            status="fulfilled",
            completed_on="2027-03-20",
        )
    with raises_code("privacy_step_completed_on_required"):
        act(set_step_status, db, export_step.id, status="done")
    done_step = act(
        set_step_status,
        db,
        export_step.id,
        status="done",
        completed_on="2027-03-18",
    )
    assert done_step.completed_on == "2027-03-18"
    fulfilled = act(
        set_request_status,
        db,
        access_request.id,
        status="fulfilled",
        completed_on="2027-03-20",
    )
    assert fulfilled.completed_on == "2027-03-20"
    with raises_code("privacy_request_closed"):
        act(add_step, db, access_request.id, label="After closure")
