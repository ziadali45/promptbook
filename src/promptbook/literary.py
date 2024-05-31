"""Literary department: script submissions and reader reports.

Every submission is logged on arrival and moves through a
declared reading flow. A production decision needs at
least one reader report; the board ranks by reader score.
"""

from __future__ import annotations

from dataclasses import dataclass

from promptbook.family import Family, TimestampedRecord
from promptbook.validation import FieldSpec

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
