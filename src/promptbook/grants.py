"""Grants and restricted funding."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from promptbook.errors import conflict, validation
from promptbook.family import Family, Page, TimestampedRecord
from promptbook.productions import get_production
from promptbook.store import Conn, Stamp, mutation, query_dicts, update_row
from promptbook.timeutil import parse_date
from promptbook.transitions import status_setter
from promptbook.validation import FieldSpec, clean_fields, require_present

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


def create_grant(
    conn: Conn,
    *,
    actor: str,
    production_id: int | None = None,
    restricted: bool = False,
    applied_on: str | None = None,
    now: Stamp = None,
    **values: Any,
) -> Grant:
    if production_id is not None:
        get_production(conn, production_id)
    cleaned = clean_fields(values, _SPECS, partial=False)
    require_present(cleaned, "grant", "code", "funder")
    if restricted and not cleaned.get("purpose"):
        raise conflict("grant_purpose_required", "a restricted grant needs a purpose")
    row = {
        **cleaned,
        "production_id": production_id,
        "received_cents": 0,
        "restricted": 1 if restricted else 0,
        "applied_on": parse_date("applied_on", applied_on).isoformat() if applied_on else None,
        "status": "draft",
    }
    return _GRANTS.create(conn, row, actor, now, unique_field="code")


def list_grants(
    conn: Conn,
    *,
    status: str | None = None,
    limit: int = 50,
    offset: int = 0,
) -> Page[Grant]:
    if status is not None and status not in STATUSES:
        raise validation("status_invalid", f"status must be one of {STATUSES}")
    return _GRANTS.page(conn, "code", limit, offset, equals={"status": status})


def receive_grant(
    conn: Conn,
    grant_id: int,
    *,
    actor: str,
    now: Stamp = None,
    **values: Any,
) -> Grant:
    """Record a received tranche against an awarded grant."""
    cleaned = clean_fields(values, {"amount_cents": _MONEY}, partial=False)
    amount_cents = cleaned.get("amount_cents") or 0
    if amount_cents <= 0:
        raise conflict("grant_amount_required", "a tranche needs an amount")
    with mutation(conn, actor, now) as (_actor, stamp):
        grant = get_grant(conn, grant_id)
        if grant.status not in ("awarded", "receiving"):
            raise conflict("grant_not_receivable", "grant is not receivable")
        if amount_cents > grant.outstanding_cents:
            raise conflict("grant_overreceived", "tranche exceeds the award")
        received = grant.received_cents + amount_cents
        status = "closed" if received == grant.amount_cents else "receiving"
        update_row(
            conn,
            "grants",
            grant_id,
            {"received_cents": received, "status": status, "updated_at": stamp},
        )
        return get_grant(conn, grant_id)


def funding_summary(conn: Conn) -> list[dict[str, Any]]:
    """Awarded, received, and outstanding cents by restriction."""
    return query_dicts(
        conn,
        """
        SELECT restricted,
               COUNT(*) AS grants,
               SUM(amount_cents) AS awarded_cents,
               SUM(received_cents) AS received_cents,
               SUM(amount_cents - received_cents) AS outstanding_cents
        FROM grants
        WHERE status IN ('awarded', 'receiving', 'closed')
        GROUP BY restricted
        ORDER BY restricted
        """,
    )
