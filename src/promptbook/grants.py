"""Grants and restricted funding."""

from __future__ import annotations

from dataclasses import dataclass

from promptbook.family import Family, TimestampedRecord
from promptbook.transitions import status_setter
from promptbook.validation import FieldSpec

STATUSES = ("draft", "applied", "awarded", "receiving", "closed", "declined")
TRANSITIONS = {
    "draft": ("applied", "declined"),
    "applied": ("awarded", "declined"),
    "awarded": ("receiving", "closed"),
    "receiving": ("closed",),
    "closed": (),
    "declined": ("draft",),
}
_MONEY = ("money_cents", (0, 2_000_000_000, False))


@dataclass(frozen=True)
class Grant(TimestampedRecord):
    code: str
    funder: str
    production_id: int | None
    amount_cents: int
    received_cents: int
    restricted: int
    purpose: str
    applied_on: str | None
    decision_on: str | None
    status: str
    notes: str

    @property
    def outstanding_cents(self) -> int:
        return self.amount_cents - self.received_cents


_GRANTS = Family("grants", Grant, "grant")
_SPECS: dict[str, FieldSpec] = {
    "code": ("code", 32),
    "funder": ("text", 160),
    "amount_cents": _MONEY,
    "purpose": ("optional_text", 300),
    "notes": ("optional_text", 500),
}

get_grant = _GRANTS.get
update_grant = _GRANTS.updater(_SPECS, unique_field="code")
set_grant_status = status_setter("grants", "grant", get_grant, STATUSES, TRANSITIONS)
