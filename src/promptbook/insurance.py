"""Insurance policies and claims.

A claim can only be opened against a policy that covered
the incident date, and a settlement can never exceed the
amount claimed. Expiring cover is reported, not assumed.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from promptbook.errors import conflict
from promptbook.family import Family, TimestampedRecord
from promptbook.store import Conn, Stamp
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
