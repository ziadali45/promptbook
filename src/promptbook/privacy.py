"""Privacy subject requests and their handling steps.

A request carries a statutory-style due date and cannot be
worked or fulfilled until the subject identity is verified.
Steps break the handling into owned pieces; fulfilment is
refused while any step is still open or blocked.
"""

from __future__ import annotations

from dataclasses import dataclass

from promptbook.family import Family, TimestampedRecord
from promptbook.validation import FieldSpec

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
