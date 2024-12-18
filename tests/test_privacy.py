"""Privacy subject requests and handling steps."""

from __future__ import annotations

import sqlite3
from typing import Any

from conftest import CliRunner, act, raises_code
from promptbook.privacy import (
    PrivacyRequest,
    add_step,
    log_request,
    overdue_requests,
    request_workload,
    set_request_status,
    set_step_status,
    steps_due,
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


def test_privacy_reports_and_refusal_reason(db: sqlite3.Connection) -> None:
    access_request = _request(db)
    act(
        add_step,
        db,
        access_request.id,
        label="Search mailing list",
        owner="Data Lead",
        due_on="2027-03-15",
    )
    overdue = overdue_requests(db, as_of="2027-04-05")
    assert overdue[0]["code"] == "PRIV-ACCESS-1"
    assert overdue[0]["days_overdue"] == 5
    workload = request_workload(db)
    assert workload[0]["open_requests"] == 1
    assert workload[0]["unverified_open"] == 1
    due_steps = steps_due(db, as_of="2027-03-20")
    assert due_steps[0]["request_code"] == "PRIV-ACCESS-1"
    assert due_steps[0]["days_overdue"] == 5
    with raises_code("privacy_refusal_reason_required"):
        act(set_request_status, db, access_request.id, status="refused")
    refused = act(
        set_request_status,
        db,
        access_request.id,
        status="refused",
        outcome_reason="Identity could not be verified",
    )
    assert refused.outcome_reason == "Identity could not be verified"
    assert overdue_requests(db, as_of="2027-04-05") == []


def _cli_request(cli: CliRunner) -> dict[str, Any]:
    return cli.ok(
        "privacy-requests",
        "add",
        "--code",
        "PRIV-CLI",
        "--subject-name",
        "Cli Subject",
        "--kind",
        "erasure",
        "--owner",
        "Data Lead",
        "--received-on",
        "2027-03-01",
        "--due-on",
        "2027-03-31",
    )


def test_privacy_cli_step_due(cli: CliRunner) -> None:
    privacy_request = _cli_request(cli)
    step = cli.ok(
        "privacy-request-steps",
        "add",
        "--id",
        str(privacy_request["id"]),
        "--label",
        "Delete profile",
        "--due-on",
        "2027-03-15",
    )
    assert step["status"] == "open"
    due = cli.ok("privacy-request-steps", "due", "--as-of", "2027-03-20")
    assert due["items"][0]["request_code"] == "PRIV-CLI"
    assert due["items"][0]["days_overdue"] == 5


def test_privacy_cli_fulfilment(cli: CliRunner) -> None:
    privacy_request = _cli_request(cli)
    request_id = str(privacy_request["id"])
    step = cli.ok(
        "privacy-request-steps",
        "add",
        "--id",
        request_id,
        "--label",
        "Delete profile",
        "--due-on",
        "2027-03-15",
    )
    working = cli.ok(
        "privacy-requests",
        "status",
        "--id",
        request_id,
        "--status",
        "in_progress",
        "--identity-verified",
        "yes",
    )
    assert working["identity_verified"] == 1
    cli.ok(
        "privacy-request-steps",
        "status",
        "--id",
        str(step["id"]),
        "--status",
        "done",
        "--completed-on",
        "2027-03-18",
    )
    fulfilled = cli.ok(
        "privacy-requests",
        "status",
        "--id",
        request_id,
        "--status",
        "fulfilled",
        "--completed-on",
        "2027-03-20",
    )
    assert fulfilled["status"] == "fulfilled"
    workload = cli.ok("privacy-requests", "workload")
    assert workload["items"][0]["open_requests"] == 0
