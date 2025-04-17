"""Co-production agreements and partner settlements.

An agreement fixes the partner share of gross in basis
points and any guarantee. Recording a settlement computes
the partner share from the gross and moves the recouped
total with it, so share arithmetic lives in one place.
"""

from __future__ import annotations

from dataclasses import dataclass

from promptbook.family import Family, TimestampedRecord
from promptbook.validation import FieldSpec

AGREEMENT_STATUSES = ("negotiating", "signed", "settling", "closed")
AGREEMENT_TRANSITIONS = {
    "negotiating": ("signed", "closed"),
    "signed": ("settling", "closed"),
    "settling": ("closed",),
    "closed": (),
}


@dataclass(frozen=True)
class CoproductionAgreement(TimestampedRecord):
    code: str
    production_id: int
    partner: str
    share_bp: int
    guarantee_cents: int
    recouped_cents: int
    signed_on: str | None
    status: str
    notes: str

    @property
    def guarantee_outstanding_cents(self) -> int:
        return max(self.guarantee_cents - self.recouped_cents, 0)


_AGREEMENTS = Family("coproduction_agreements", CoproductionAgreement, "coproduction_agreement")
_AGREEMENT_SPECS: dict[str, FieldSpec] = {
    "code": ("code", 32),
    "partner": ("text", 200),
    "share_bp": ("int", (0, 10000, False)),
    "guarantee_cents": ("money_cents", (0, 10_000_000_000, False)),
    "notes": ("optional_text", 500),
}
