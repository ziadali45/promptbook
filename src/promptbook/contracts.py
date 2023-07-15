"""Contracts and fees for people, per production or company."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from promptbook.family import Family, TimestampedRecord
from promptbook.people import get_person
from promptbook.productions import get_production
from promptbook.store import Conn, query_dicts
from promptbook.timeutil import parse_date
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


def production_contracts(conn: Conn, production_id: int) -> list[dict[str, Any]]:
    """Contracts charged to one production, with fee totals."""
    get_production(conn, production_id)
    return query_dicts(
        conn,
        """
        SELECT c.id AS contract_id, p.code AS person_code,
               p.name AS person_name, c.kind, c.fee_cents,
               c.status, c.starts_on, c.ends_on
        FROM contracts c
        JOIN people p ON p.id = c.person_id
        WHERE c.production_id = ?
        ORDER BY c.status, p.name
        """,
        (production_id,),
    )


def contracts_ending(conn: Conn, *, as_of: str) -> list[dict[str, Any]]:
    """Signed or active contracts ending on or after a date."""
    day = parse_date("as_of", as_of).isoformat()
    return query_dicts(
        conn,
        """
        SELECT c.id AS contract_id, p.name AS person_name,
               pr.code AS production_code, c.kind, c.ends_on,
               c.fee_cents, c.status
        FROM contracts c
        JOIN people p ON p.id = c.person_id
        LEFT JOIN productions pr ON pr.id = c.production_id
        WHERE c.status IN ('signed', 'active')
          AND c.ends_on IS NOT NULL AND c.ends_on >= ?
        ORDER BY c.ends_on, p.name
        """,
        (day,),
    )
