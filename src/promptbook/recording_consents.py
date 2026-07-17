"""Performance recording consents: who may be filmed.

Consent is scoped and dated per person per production;
withdrawal is recorded, never deleted, so archive footage
can be audited against the consent that covered it.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from promptbook.analytics_common import count_by, share_bp
from promptbook.errors import conflict, validation
from promptbook.family import Family, TimestampedRecord
from promptbook.people import get_person
from promptbook.productions import get_production
from promptbook.store import Conn, Stamp, query_dicts
from promptbook.timeutil import parse_date

CONSENT_SCOPES = ("archive", "broadcast", "marketing", "education")
CONSENT_STATUSES = ("granted", "withdrawn", "expired")


@dataclass(frozen=True)
class RecordingConsent(TimestampedRecord):
    production_id: int
    person_id: int
    scope: str
    granted_on: str
    expires_on: str | None
    status: str
    notes: str


_CONSENTS = Family(
    "performance_recording_consents", RecordingConsent, "recording_consent"
)
get_recording_consent = _CONSENTS.get
list_recording_consents = _CONSENTS.child_lister(
    get_production,
    "production_id",
    "granted_on",
    status_choices=CONSENT_STATUSES,
)


def grant_recording_consent(
    conn: Conn,
    production_id: int,
    person_id: int,
    *,
    actor: str,
    granted_on: str,
    scope: str = "archive",
    expires_on: str | None = None,
    now: Stamp = None,
) -> RecordingConsent:
    """Record one person's recording consent."""
    production = get_production(conn, production_id)
    person = get_person(conn, person_id)
    if scope not in CONSENT_SCOPES:
        raise validation("consent_scope", "unknown consent scope")
    granted = parse_date("granted_on", granted_on).isoformat()
    expires = parse_date("expires_on", expires_on).isoformat() if expires_on else None
    if expires is not None and expires < granted:
        raise conflict("consent_window", "consent expires before it is granted")
    existing = query_dicts(
        conn,
        "SELECT id FROM performance_recording_consents"
        " WHERE production_id = ? AND person_id = ? AND scope = ?"
        " AND status = 'granted'",
