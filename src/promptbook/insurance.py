"""Insurance policies and claims.

A claim can only be opened against a policy that covered
the incident date, and a settlement can never exceed the
amount claimed. Expiring cover is reported, not assumed.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import timedelta
from typing import Any

from promptbook.errors import conflict
from promptbook.family import Family, TimestampedRecord
from promptbook.productions import get_production
from promptbook.store import Conn, Stamp, mutation, query_dicts, update_row
from promptbook.timeutil import parse_date
from promptbook.transitions import status_setter
from promptbook.validation import FieldSpec, clean_fields, require_present

POLICY_KINDS = ("public_liability", "employers", "property", "cancellation", "travel", "other")
POLICY_STATUSES = ("active", "expired", "cancelled", "renewed")
POLICY_TRANSITIONS = {
    "active": ("expired", "cancelled", "renewed"),
    "expired": ("active",),
    "cancelled": (),
    "renewed": (),
}
_COVER_MONEY = ("money_cents", (0, 10_000_000_000, False))


@dataclass(frozen=True)
class InsurancePolicy(TimestampedRecord):
    code: str
    insurer: str
    kind: str
    cover_cents: int
    premium_cents: int
    starts_on: str
    ends_on: str
    status: str
    notes: str


_POLICIES = Family("insurance_policies", InsurancePolicy, "insurance_policy")
_POLICY_SPECS: dict[str, FieldSpec] = {
    "code": ("code", 32),
    "insurer": ("text", 160),
    "kind": ("choice", POLICY_KINDS),
    "cover_cents": _COVER_MONEY,
    "premium_cents": _COVER_MONEY,
    "notes": ("optional_text", 500),
}
get_policy = _POLICIES.get
update_policy = _POLICIES.updater(_POLICY_SPECS, unique_field="code")
list_policies = _POLICIES.lister("ends_on", {"status": POLICY_STATUSES}, active=False)


def create_policy(
    conn: Conn,
    *,
    actor: str,
    starts_on: str,
    ends_on: str,
    now: Stamp = None,
    **values: Any,
) -> InsurancePolicy:
    """Record a policy; cover must run forwards."""
    cleaned = clean_fields(values, _POLICY_SPECS, partial=False)
    require_present(cleaned, "insurance_policy", "code", "insurer", "kind")
    start = parse_date("starts_on", starts_on)
    finish = parse_date("ends_on", ends_on)
    if finish < start:
        raise conflict("policy_window_invalid", "policy must end on or after it starts")
    row = {
        **cleaned,
        "cover_cents": cleaned.get("cover_cents") or 0,
        "premium_cents": cleaned.get("premium_cents") or 0,
        "starts_on": start.isoformat(),
        "ends_on": finish.isoformat(),
        "status": "active",
    }
    return _POLICIES.create(conn, row, actor, now, unique_field="code")


set_policy_status = status_setter(
    "insurance_policies", "insurance_policy", get_policy, POLICY_STATUSES, POLICY_TRANSITIONS
)


CLAIM_STATUSES = ("open", "assessing", "settled", "rejected", "withdrawn")
CLAIM_TRANSITIONS = {
    "open": ("assessing", "rejected", "withdrawn"),
    "assessing": ("settled", "rejected", "withdrawn"),
    "settled": (),
    "rejected": ("open",),
    "withdrawn": ("open",),
}


@dataclass(frozen=True)
class InsuranceClaim(TimestampedRecord):
    policy_id: int
    production_id: int | None
    claimed_on: str
    incident_on: str
    amount_cents: int
    settled_cents: int
    status: str
    notes: str

    @property
    def outstanding_cents(self) -> int:
        return self.amount_cents - self.settled_cents


_CLAIMS = Family("insurance_claims", InsuranceClaim, "insurance_claim")
_CLAIM_SPECS: dict[str, FieldSpec] = {
    "amount_cents": _COVER_MONEY,
    "notes": ("optional_text", 500),
}
get_claim = _CLAIMS.get
update_claim = _CLAIMS.updater({"notes": ("optional_text", 500)})
list_claims = _CLAIMS.child_lister(get_policy, "policy_id", "claimed_on", CLAIM_STATUSES)


def open_claim(
    conn: Conn,
    policy_id: int,
    *,
    actor: str,
    claimed_on: str,
    incident_on: str,
    production_id: int | None = None,
    now: Stamp = None,
    **values: Any,
) -> InsuranceClaim:
    """Open a claim; the incident must fall inside cover."""
    cleaned = clean_fields(values, _CLAIM_SPECS, partial=False)
    amount = int(cleaned.get("amount_cents") or 0)
    if amount <= 0:
        raise conflict("claim_amount_required", "a claim needs an amount")
    incident = parse_date("incident_on", incident_on).isoformat()
    claimed = parse_date("claimed_on", claimed_on).isoformat()
    if claimed < incident:
        raise conflict("claim_before_incident", "claim cannot precede the incident")
    if production_id is not None:
        get_production(conn, production_id)
    with mutation(conn, actor, now):
        policy = get_policy(conn, policy_id)
        if not policy.starts_on <= incident <= policy.ends_on:
            raise conflict("claim_outside_cover", "incident falls outside the policy window")
        if amount > policy.cover_cents and policy.cover_cents > 0:
            raise conflict("claim_exceeds_cover", "claim exceeds the cover limit")
        row = {
            **cleaned,
            "policy_id": policy_id,
            "production_id": production_id,
            "claimed_on": claimed,
            "incident_on": incident,
            "amount_cents": amount,
            "settled_cents": 0,
            "status": "open",
        }
        return _CLAIMS.create(conn, row, actor, now)


set_claim_status = status_setter(
    "insurance_claims", "insurance_claim", get_claim, CLAIM_STATUSES, CLAIM_TRANSITIONS
)


def settle_claim(
    conn: Conn,
    claim_id: int,
    *,
    actor: str,
    settled_cents: int,
    now: Stamp = None,
) -> InsuranceClaim:
    """Settle a claim for no more than was claimed."""
    if isinstance(settled_cents, bool) or not isinstance(settled_cents, int):
        raise conflict("claim_settlement_invalid", "settlement must be integer cents")
    if settled_cents < 0:
        raise conflict("claim_settlement_invalid", "settlement cannot be negative")
    with mutation(conn, actor, now) as (_actor, stamp):
        claim = get_claim(conn, claim_id)
        if claim.status not in ("open", "assessing"):
            raise conflict("claim_not_settleable", "claim is not open for settlement")
        if settled_cents > claim.amount_cents:
            raise conflict("claim_oversettled", "settlement exceeds the amount claimed")
        update_row(
            conn,
            "insurance_claims",
            claim_id,
            {"settled_cents": settled_cents, "status": "settled", "updated_at": stamp},
        )
        return get_claim(conn, claim_id)


def expiring_policies(conn: Conn, *, as_of: str, within_days: int = 60) -> list[dict[str, Any]]:
    """Active policies ending inside the horizon."""
    if isinstance(within_days, bool) or not isinstance(within_days, int):
        raise conflict("horizon_invalid", "within_days must be an integer")
    if not 0 <= within_days <= 730:
        raise conflict("horizon_invalid", "within_days must be 0..730")
    day = parse_date("as_of", as_of)
    horizon = (day + timedelta(days=within_days)).isoformat()
    return query_dicts(
        conn,
        """
        SELECT id AS policy_id, code, insurer, kind, ends_on,
               cover_cents, premium_cents
        FROM insurance_policies
        WHERE status = 'active' AND ends_on BETWEEN ? AND ?
        ORDER BY ends_on, code
        """,
        (day.isoformat(), horizon),
    )
