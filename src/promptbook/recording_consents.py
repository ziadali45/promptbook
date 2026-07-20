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
        (production.id, person.id, scope),
    )
    if existing:
        raise conflict("consent_granted", "consent already granted")
    return _CONSENTS.create(
        conn,
        {
            "production_id": production.id,
            "person_id": person.id,
            "scope": scope,
            "granted_on": granted,
            "expires_on": expires,
            "status": "granted",
        },
        actor,
        now,
    )


def withdraw_recording_consent(
    conn: Conn, consent_id: int, *, actor: str, now: Stamp = None
) -> RecordingConsent:
    """Withdraw a granted recording consent."""
    consent = get_recording_consent(conn, consent_id)
    if consent.status != "granted":
        raise conflict("consent_not_granted", "consent is not granted")
    return _CONSENTS.update(conn, consent_id, {"status": "withdrawn"}, actor, now)


def recording_consent_summary(conn: Conn, production_id: int) -> dict[str, Any]:
    """Consent coverage by scope for one production."""
    consent_rows = query_dicts(
        conn,
        "SELECT scope, status, person_id"
        " FROM performance_recording_consents WHERE production_id = ?",
        (production_id,),
    )
    granted_rows = [row for row in consent_rows if row["status"] == "granted"]
    return {
        "production_id": production_id,
        "consents": len(consent_rows),
        "granted": len(granted_rows),
        "by_scope": count_by(granted_rows, "scope", CONSENT_SCOPES),
        "people_covered": len({int(row["person_id"]) for row in granted_rows}),
        "granted_bp": share_bp(len(granted_rows), len(consent_rows)),
    }
