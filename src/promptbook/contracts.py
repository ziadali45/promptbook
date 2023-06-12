"""Contracts and fees for people, per production or company."""

from __future__ import annotations

from dataclasses import dataclass

from promptbook.family import Family, TimestampedRecord
from promptbook.people import get_person
from promptbook.productions import get_production
from promptbook.transitions import status_setter
from promptbook.validation import FieldSpec

KINDS = ("session", "weekly", "buyout", "royalty_share", "volunteer")
STATUSES = ("draft", "signed", "active", "completed", "cancelled")
TRANSITIONS = {
    "draft": ("signed", "cancelled"),
    "signed": ("active", "cancelled"),
    "active": ("completed", "cancelled"),
    "completed": (),
    "cancelled": ("draft",),
}


@dataclass(frozen=True)
class Contract(TimestampedRecord):
    person_id: int
    production_id: int | None
    kind: str
    starts_on: str | None
    ends_on: str | None
    fee_cents: int | None
    payment_terms: str
    status: str
    notes: str


_CONTRACTS = Family("contracts", Contract, "contract")
_SPECS: dict[str, FieldSpec] = {
    "kind": ("choice", KINDS),
    "fee_cents": ("money_cents", (0, 2_000_000_000, False)),
    "payment_terms": ("optional_text", 300),
    "notes": ("optional_text", 500),
}

get_contract = _CONTRACTS.get
list_contracts = _CONTRACTS.child_lister(
    get_person, "person_id", "starts_on", status_choices=STATUSES
)
update_contract = _CONTRACTS.updater(_SPECS)
set_contract_status = status_setter("contracts", "contract", get_contract, STATUSES, TRANSITIONS)
create_contract = _CONTRACTS.child_creator(
    get_person,
    "person_id",
    _SPECS,
    defaults={"kind": "session"},
    extra={"status": "draft"},
    dates=("starts_on", "ends_on"),
    refs=(("production_id", get_production),),
)
