"""Privacy subject requests and their handling steps.

A request carries a statutory-style due date and cannot be
worked or fulfilled until the subject identity is verified.
Steps break the handling into owned pieces; fulfilment is
refused while any step is still open or blocked.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from promptbook.errors import conflict
from promptbook.family import Family, TimestampedRecord
from promptbook.store import Conn, Stamp, mutation, query_dicts
from promptbook.timeutil import as_of_day, parse_date
from promptbook.transitions import status_setter
from promptbook.validation import FieldSpec, clean_fields, require_present

REQUEST_KINDS = ("access", "erasure", "rectification", "portability", "objection")
REQUEST_STATUSES = ("received", "in_progress", "fulfilled", "refused", "withdrawn")
REQUEST_TRANSITIONS = {
    "received": ("in_progress", "refused", "withdrawn"),
    "in_progress": ("fulfilled", "refused", "withdrawn", "received"),
    "fulfilled": ("in_progress",),
    "refused": ("received",),
    "withdrawn": ("received",),
}


@dataclass(frozen=True)
class PrivacyRequest(TimestampedRecord):
    code: str
    subject_name: str
    kind: str
    owner: str
    identity_verified: int
    received_on: str
    due_on: str | None
    completed_on: str | None
    outcome_reason: str
    status: str
    notes: str


_REQUESTS = Family("privacy_requests", PrivacyRequest, "privacy_request")
_REQUEST_SPECS: dict[str, FieldSpec] = {
    "code": ("code", 32),
    "subject_name": ("text", 200),
    "kind": ("choice", REQUEST_KINDS),
    "owner": ("optional_text", 160),
    "identity_verified": ("flag", None),
    "outcome_reason": ("optional_text", 500),
    "notes": ("optional_text", 500),
}
get_request = _REQUESTS.get
update_request = _REQUESTS.updater(_REQUEST_SPECS, unique_field="code")
list_requests = _REQUESTS.lister(
    "received_on",
    {"status": REQUEST_STATUSES},
    active=False,
)


log_request = _REQUESTS.creator(
    _REQUEST_SPECS,
    "code",
    "subject_name",
    "kind",
    defaults={
        "identity_verified": 0,
        "completed_on": None,
        "status": "received",
    },
    active=False,
    dates=("received_on", "due_on"),
    required_dates=("received_on",),
    window=(
        "received_on",
        "due_on",
        "privacy_due_before_received",
        "a privacy request cannot be due before it is received",
    ),
    unique_field="code",
)


def _request_guard(
    conn: Conn,
    request: PrivacyRequest,
    target: str,
    extra: dict[str, Any],
) -> None:
    for optional_field in ("identity_verified", "completed_on", "outcome_reason"):
        if extra.get(optional_field) is None:
            extra.pop(optional_field, None)
    if "identity_verified" in extra:
        extra["identity_verified"] = int(bool(extra["identity_verified"]))
    verified = extra.get("identity_verified", request.identity_verified)
    if target in ("in_progress", "fulfilled") and not verified:
        raise conflict("privacy_identity_unverified", "verify identity first")
    if target == "fulfilled":
        completed_raw = extra.get("completed_on")
        if not completed_raw:
            raise conflict("privacy_completed_on_required", "date is required")
        completed_day = parse_date("completed_on", completed_raw).isoformat()
        if completed_day < request.received_on:
            raise conflict("privacy_completed_before_received", "too early")
        open_steps = query_dicts(
            conn,
            """
            SELECT COUNT(*) AS unfinished FROM privacy_request_steps
            WHERE request_id = ? AND status IN ('open', 'blocked')
            """,
            (request.id,),
        )
        if int(open_steps[0]["unfinished"]):
            raise conflict("privacy_steps_open", "finish or drop every step first")
        extra["completed_on"] = completed_day
    if target == "refused":
        reason = str(extra.get("outcome_reason") or request.outcome_reason).strip()
        if not reason:
            raise conflict("privacy_refusal_reason_required", "record a reason")
        extra["outcome_reason"] = reason
    if target == "received" or (target == "in_progress" and request.status == "fulfilled"):
        extra["completed_on"] = None
        extra["outcome_reason"] = ""


set_request_status = status_setter(
    "privacy_requests",
    "privacy_request",
    get_request,
    REQUEST_STATUSES,
    REQUEST_TRANSITIONS,
    guard=_request_guard,
)

STEP_STATUSES = ("open", "blocked", "done", "dropped")
STEP_TRANSITIONS = {
    "open": ("blocked", "done", "dropped"),
    "blocked": ("open", "done", "dropped"),
    "done": ("open",),
    "dropped": ("open",),
}


@dataclass(frozen=True)
class PrivacyRequestStep(TimestampedRecord):
    request_id: int
    label: str
    owner: str
    due_on: str | None
    completed_on: str | None
    status: str
    notes: str


_STEPS = Family("privacy_request_steps", PrivacyRequestStep, "privacy_request_step")
_STEP_SPECS: dict[str, FieldSpec] = {
    "label": ("text", 240),
    "owner": ("optional_text", 160),
    "notes": ("optional_text", 500),
}
get_step = _STEPS.get
update_step = _STEPS.updater(_STEP_SPECS)
list_steps = _STEPS.child_lister(get_request, "request_id", "due_on", STEP_STATUSES)


def add_step(
    conn: Conn,
    request_id: int,
    *,
    actor: str,
    due_on: str | None = None,
    now: Stamp = None,
    **values: Any,
) -> PrivacyRequestStep:
    """Add a handling step inside the request window."""
    step_values = clean_fields(values, _STEP_SPECS, partial=False)
    require_present(step_values, "privacy_request_step", "label")
    with mutation(conn, actor, now):
        privacy_request = get_request(conn, request_id)
        if privacy_request.status not in ("received", "in_progress"):
            raise conflict("privacy_request_closed", "closed requests take no steps")
        step_due = parse_date("due_on", due_on).isoformat() if due_on else None
        if step_due is not None and step_due < privacy_request.received_on:
            raise conflict("privacy_step_due_before_received", "step due too early")
        if (
            step_due is not None
            and privacy_request.due_on is not None
            and step_due > privacy_request.due_on
        ):
            raise conflict("privacy_step_due_after_request", "step due too late")
        step_row = {
            **step_values,
            "request_id": request_id,
            "due_on": step_due,
            "completed_on": None,
            "status": "open",
        }
        return _STEPS.create(conn, step_row, actor, now)


def _step_guard(
    conn: Conn,
    step: PrivacyRequestStep,
    target: str,
    extra: dict[str, Any],
) -> None:
    if target == "done":
        completed_raw = extra.get("completed_on")
        if not completed_raw:
            raise conflict("privacy_step_completed_on_required", "date is required")
        step_completed = parse_date("completed_on", completed_raw).isoformat()
        parent_request = get_request(conn, step.request_id)
        if step_completed < parent_request.received_on:
            raise conflict("privacy_step_completed_before_received", "too early")
        extra["completed_on"] = step_completed
    if target == "open":
        extra["completed_on"] = None


set_step_status = status_setter(
    "privacy_request_steps",
    "privacy_request_step",
    get_step,
    STEP_STATUSES,
    STEP_TRANSITIONS,
    guard=_step_guard,
)


def overdue_requests(conn: Conn, *, as_of: str) -> list[dict[str, Any]]:
    """Open privacy requests past their due date."""
    privacy_day = as_of_day(as_of)
    return query_dicts(
        conn,
        """
        SELECT id AS request_id, code, subject_name, kind, owner,
               received_on, due_on, status,
               CAST(julianday(?) - julianday(due_on)
                    AS INTEGER) AS days_overdue
        FROM privacy_requests
        WHERE status IN ('received', 'in_progress')
          AND due_on IS NOT NULL AND due_on < ?
        ORDER BY due_on, code
        """,
        (privacy_day, privacy_day),
    )


def request_workload(conn: Conn) -> list[dict[str, Any]]:
    """Open and closed privacy requests per owner and kind."""
    return query_dicts(
        conn,
        """
        SELECT owner, kind, COUNT(*) AS requests,
               SUM(CASE WHEN status IN ('received', 'in_progress')
                        THEN 1 ELSE 0 END) AS open_requests,
               SUM(CASE WHEN status = 'fulfilled'
                        THEN 1 ELSE 0 END) AS fulfilled_requests,
               SUM(CASE WHEN identity_verified = 0
                         AND status IN ('received', 'in_progress')
                        THEN 1 ELSE 0 END) AS unverified_open
        FROM privacy_requests
        GROUP BY owner, kind
        ORDER BY open_requests DESC, owner, kind
        """,
    )


def steps_due(conn: Conn, *, as_of: str) -> list[dict[str, Any]]:
    """Open or blocked privacy steps due by a date."""
    step_day = as_of_day(as_of)
    return query_dicts(
        conn,
        """
        SELECT s.id AS step_id, r.code AS request_code,
               s.label, s.owner, s.due_on, s.status,
               CAST(julianday(?) - julianday(s.due_on)
                    AS INTEGER) AS days_overdue
        FROM privacy_request_steps s
        JOIN privacy_requests r ON r.id = s.request_id
        WHERE s.status IN ('open', 'blocked')
          AND s.due_on IS NOT NULL AND s.due_on <= ?
        ORDER BY s.due_on, r.code, s.id
        """,
        (step_day, step_day),
    )
