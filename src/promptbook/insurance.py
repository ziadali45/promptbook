"""Insurance policies and claims.

A claim can only be opened against a policy that covered
the incident date, and a settlement can never exceed the
amount claimed. Expiring cover is reported, not assumed.
"""

from __future__ import annotations

from dataclasses import dataclass

from promptbook.family import Family, TimestampedRecord
from promptbook.validation import FieldSpec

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
