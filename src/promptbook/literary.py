"""Literary department: script submissions and reader reports.

Every submission is logged on arrival and moves through a
declared reading flow. A production decision needs at
least one reader report; the board ranks by reader score.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from promptbook.errors import conflict
from promptbook.family import Family, TimestampedRecord
from promptbook.store import Conn, Stamp, query_dicts
from promptbook.timeutil import parse_date
from promptbook.transitions import status_setter
from promptbook.validation import FieldSpec, clean_fields, require_present

SUBMISSION_STATUSES = ("received", "reading", "shortlisted", "commissioned", "declined")
SUBMISSION_TRANSITIONS = {
    "received": ("reading", "declined"),
    "reading": ("shortlisted", "declined"),
    "shortlisted": ("commissioned", "declined"),
    "commissioned": (),
    "declined": ("received",),
}
RECOMMENDATIONS = ("produce", "develop", "consider", "decline")


@dataclass(frozen=True)
class ScriptSubmission(TimestampedRecord):
    code: str
    title: str
    writer: str
    submitted_on: str
    cast_size: int | None
    running_minutes: int | None
    status: str
    notes: str


_SUBMISSIONS = Family("script_submissions", ScriptSubmission, "script_submission")
_SUBMISSION_SPECS: dict[str, FieldSpec] = {
    "code": ("code", 32),
    "title": ("text", 200),
    "writer": ("text", 160),
    "cast_size": ("int", (1, 200, False)),
    "running_minutes": ("int", (1, 600, False)),
    "notes": ("optional_text", 500),
}
get_submission = _SUBMISSIONS.get
update_submission = _SUBMISSIONS.updater(_SUBMISSION_SPECS, unique_field="code")
list_submissions = _SUBMISSIONS.lister(
    "submitted_on", {"status": SUBMISSION_STATUSES}, active=False
)


def log_submission(
    conn: Conn,
    *,
    actor: str,
    submitted_on: str,
    now: Stamp = None,
    **values: Any,
) -> ScriptSubmission:
    """Log an arriving script as received."""
    cleaned = clean_fields(values, _SUBMISSION_SPECS, partial=False)
    require_present(cleaned, "script_submission", "code", "title", "writer")
    row = {
        **cleaned,
        "submitted_on": parse_date("submitted_on", submitted_on).isoformat(),
        "status": "received",
    }
    return _SUBMISSIONS.create(conn, row, actor, now, unique_field="code")


def _submission_guard(
    conn: Conn, submission: ScriptSubmission, target: str, extra: dict[str, Any]
) -> None:
    if target in ("shortlisted", "commissioned"):
        counted = query_dicts(
            conn,
            "SELECT COUNT(*) AS reports FROM reader_reports WHERE submission_id = ?",
            (submission.id,),
        )[0]
        if int(counted["reports"]) == 0:
            raise conflict(
                "submission_unread", "a submission needs a reader report before this step"
            )


set_submission_status = status_setter(
    "script_submissions",
    "script_submission",
    get_submission,
    SUBMISSION_STATUSES,
    SUBMISSION_TRANSITIONS,
    guard=_submission_guard,
)


@dataclass(frozen=True)
class ReaderReport(TimestampedRecord):
    submission_id: int
    reader: str
    reported_on: str
    score: int | None
    recommendation: str
    summary: str
    notes: str


_REPORTS = Family("reader_reports", ReaderReport, "reader_report")
_REPORT_SPECS: dict[str, FieldSpec] = {
    "reader": ("text", 160),
    "score": ("int", (0, 100, False)),
    "recommendation": ("choice", RECOMMENDATIONS),
    "summary": ("optional_text", 1000),
    "notes": ("optional_text", 500),
}
get_report = _REPORTS.get
update_report = _REPORTS.updater(_REPORT_SPECS)
list_reports = _REPORTS.child_lister(get_submission, "submission_id", "reported_on")
