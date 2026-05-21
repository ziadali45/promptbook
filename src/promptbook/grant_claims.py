"""Grant claims: drawing down awarded funding with evidence.

Claims cannot exceed the grant's unclaimed balance, and
restricted grants demand an evidence reference before a
claim can be submitted to the funder.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from promptbook.analytics_common import share_bp
from promptbook.errors import conflict, validation
from promptbook.family import Family, TimestampedRecord
from promptbook.grants import get_grant
from promptbook.store import Conn, Stamp, query_dicts
from promptbook.timeutil import parse_date

CLAIM_STATUSES = ("submitted", "approved", "paid", "rejected")


@dataclass(frozen=True)
class GrantClaim(TimestampedRecord):
    grant_id: int
    claimed_on: str
    amount_cents: int
    evidence_ref: str
    status: str
    notes: str


_CLAIMS = Family("grant_claims", GrantClaim, "grant_claim")
get_grant_claim = _CLAIMS.get
list_grant_claims = _CLAIMS.child_lister(
    get_grant, "grant_id", "claimed_on", status_choices=CLAIM_STATUSES
