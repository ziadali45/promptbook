"""Legacy pledges and estate receipts.

A pledged legacy moves through notification and probate
before money arrives. Recording a receipt moves the
pledge received total with it, and receipts beyond the
estimated value are refused until the estimate is
revised, so forecasts never silently overstate.
"""

from __future__ import annotations

from dataclasses import dataclass

from promptbook.family import Family, TimestampedRecord
from promptbook.validation import FieldSpec

PLEDGE_STATUSES = ("pledged", "notified", "probate", "received", "closed")
PLEDGE_TRANSITIONS = {
    "pledged": ("notified", "closed"),
    "notified": ("probate", "closed"),
    "probate": ("received", "closed"),
    "received": ("closed",),
    "closed": (),
}


@dataclass(frozen=True)
class LegacyPledge(TimestampedRecord):
    code: str
    donor_name: str
    estimated_cents: int
    received_cents: int
    solicitor: str
    pledged_on: str | None
    status: str
    notes: str

    @property
    def outstanding_cents(self) -> int:
        return max(self.estimated_cents - self.received_cents, 0)


_PLEDGES = Family("legacy_pledges", LegacyPledge, "legacy_pledge")
_PLEDGE_SPECS: dict[str, FieldSpec] = {
    "code": ("code", 32),
    "donor_name": ("text", 200),
    "estimated_cents": ("money_cents", (0, 10_000_000_000, False)),
    "solicitor": ("optional_text", 200),
    "notes": ("optional_text", 500),
}
