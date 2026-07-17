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
