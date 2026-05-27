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
)


def _claimed_total(conn: Conn, grant_id: int) -> int:
    claim_rows = query_dicts(
        conn,
        "SELECT amount_cents FROM grant_claims WHERE grant_id = ?"
        " AND status != 'rejected'",
        (grant_id,),
    )
    return sum(int(row["amount_cents"]) for row in claim_rows)


def submit_grant_claim(
    conn: Conn,
    grant_id: int,
    *,
    actor: str,
    claimed_on: str,
    amount_cents: int,
    evidence_ref: str = "",
    now: Stamp = None,
) -> GrantClaim:
    """Submit a drawdown claim against an awarded grant."""
    grant = get_grant(conn, grant_id)
    if amount_cents <= 0:
        raise validation("claim_amount", "claim amount must be positive")
    if grant.restricted and not evidence_ref.strip():
        raise conflict("claim_evidence", "restricted grants need evidence")
    if _claimed_total(conn, grant.id) + amount_cents > grant.amount_cents:
        raise conflict("claim_overdrawn", "claims exceed the grant amount")
    return _CLAIMS.create(
        conn,
        {
            "grant_id": grant.id,
            "claimed_on": parse_date("claimed_on", claimed_on).isoformat(),
            "amount_cents": amount_cents,
            "evidence_ref": evidence_ref.strip(),
            "status": "submitted",
        },
        actor,
        now,
    )


def decide_grant_claim(
    conn: Conn,
    claim_id: int,
    *,
    actor: str,
    approve: bool = True,
    now: Stamp = None,
) -> GrantClaim:
    """Approve or reject a submitted grant claim."""
    claim = get_grant_claim(conn, claim_id)
    if claim.status != "submitted":
        raise conflict("claim_decided", "grant claim already decided")
    return _CLAIMS.update(
        conn,
        claim_id,
        {"status": "approved" if approve else "rejected"},
        actor,
        now,
    )


def pay_grant_claim(
    conn: Conn, claim_id: int, *, actor: str, now: Stamp = None
) -> GrantClaim:
    """Mark an approved grant claim as paid by the funder."""
    claim = get_grant_claim(conn, claim_id)
    if claim.status != "approved":
        raise conflict("claim_unapproved", "only approved claims can be paid")
    return _CLAIMS.update(conn, claim_id, {"status": "paid"}, actor, now)


def grant_claim_summary(conn: Conn, grant_id: int) -> dict[str, Any]:
    """Drawdown progress against one grant's award."""
    grant = get_grant(conn, grant_id)
    claim_rows = query_dicts(
        conn,
        "SELECT status, amount_cents FROM grant_claims WHERE grant_id = ?",
        (grant_id,),
    )
    paid = sum(
        int(row["amount_cents"]) for row in claim_rows if row["status"] == "paid"
    )
    claimed = _claimed_total(conn, grant_id)
    return {
        "grant_id": grant_id,
        "claims": len(claim_rows),
        "claimed_cents": claimed,
        "paid_cents": paid,
        "unclaimed_cents": grant.amount_cents - claimed,
        "drawn_bp": share_bp(claimed, grant.amount_cents),
    }
