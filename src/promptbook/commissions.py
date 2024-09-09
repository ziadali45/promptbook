"""Commissioned writing and its payment instalments.

A commission carries a total fee; instalments schedule
that fee in stages (signing, first draft, delivery) and
can never schedule or pay past the fee itself.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from promptbook.errors import conflict
from promptbook.family import Family, TimestampedRecord
from promptbook.productions import get_production
from promptbook.store import Conn, Stamp, audit_event, mutation, query_dicts, update_row
from promptbook.timeutil import parse_date
from promptbook.transitions import status_setter
from promptbook.validation import FieldSpec, clean_fields, require_present

COMMISSION_STATUSES = (
    "briefed",
    "drafting",
    "delivered",
    "accepted",
    "produced",
    "abandoned",
)
COMMISSION_TRANSITIONS = {
    "briefed": ("drafting", "abandoned"),
    "drafting": ("delivered", "abandoned"),
    "delivered": ("accepted", "drafting"),
    "accepted": ("produced",),
    "produced": (),
    "abandoned": ("briefed",),
}

_FEE = ("money_cents", (0, 10_000_000_000, False))


@dataclass(frozen=True)
class Commission(TimestampedRecord):
    code: str
    title: str
    writer: str
    production_id: int | None
    fee_cents: int
    paid_cents: int
    commissioned_on: str | None
    delivery_due_on: str | None
    status: str
    notes: str

    @property
    def unpaid_cents(self) -> int:
        return self.fee_cents - self.paid_cents


_COMMISSIONS = Family("commissions", Commission, "commission")
_COMMISSION_SPECS: dict[str, FieldSpec] = {
    "code": ("code", 32),
    "title": ("text", 200),
    "writer": ("text", 160),
    "fee_cents": _FEE,
    "notes": ("optional_text", 500),
}
get_commission = _COMMISSIONS.get
update_commission = _COMMISSIONS.updater(_COMMISSION_SPECS, unique_field="code")
list_commissions = _COMMISSIONS.lister(
    "code", {"status": COMMISSION_STATUSES}, active=False
)
