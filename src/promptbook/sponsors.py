"""Sponsors and promised benefits.

Pledges are tracked against money received, and every
promised benefit (programme credit, tickets, signage)
has a delivery state so nothing promised is forgotten.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from promptbook.errors import conflict
from promptbook.family import Family, TimestampedRecord
from promptbook.productions import get_production
from promptbook.store import Conn, Stamp, mutation, query_dicts, update_row
from promptbook.timeutil import parse_date
from promptbook.transitions import status_setter
from promptbook.validation import FieldSpec, clean_fields, require_present

TIERS = ("title", "presenting", "partner", "supporter")
SPONSOR_STATUSES = ("prospect", "confirmed", "active", "completed", "lapsed")
SPONSOR_TRANSITIONS = {
    "prospect": ("confirmed", "lapsed"),
    "confirmed": ("active", "lapsed"),
    "active": ("completed", "lapsed"),
    "completed": (),
    "lapsed": ("prospect",),
}
_SPONSOR_MONEY = ("money_cents", (0, 10_000_000_000, False))


@dataclass(frozen=True)
class Sponsor(TimestampedRecord):
    code: str
    name: str
    contact: str
    tier: str
    pledged_cents: int
    received_cents: int
    starts_on: str | None
    ends_on: str | None
    status: str
    notes: str

    @property
    def outstanding_cents(self) -> int:
        return self.pledged_cents - self.received_cents


_SPONSORS = Family("sponsors", Sponsor, "sponsor")
_SPONSOR_SPECS: dict[str, FieldSpec] = {
    "code": ("code", 32),
    "name": ("text", 160),
    "contact": ("optional_text", 200),
    "tier": ("choice", TIERS),
    "pledged_cents": _SPONSOR_MONEY,
    "notes": ("optional_text", 500),
}
get_sponsor = _SPONSORS.get
update_sponsor = _SPONSORS.updater(_SPONSOR_SPECS, unique_field="code")
list_sponsors = _SPONSORS.lister("code", {"status": SPONSOR_STATUSES}, active=False)


def create_sponsor(
    conn: Conn,
    *,
    actor: str,
    starts_on: str | None = None,
    ends_on: str | None = None,
    now: Stamp = None,
    **values: Any,
) -> Sponsor:
    """Record a sponsor prospect with its pledge."""
    cleaned = clean_fields(values, _SPONSOR_SPECS, partial=False)
    require_present(cleaned, "sponsor", "code", "name")
    start = parse_date("starts_on", starts_on) if starts_on else None
    finish = parse_date("ends_on", ends_on) if ends_on else None
    if start is not None and finish is not None and finish < start:
        raise conflict("sponsor_window_invalid", "sponsorship must end after it starts")
    row = {
        **cleaned,
        "tier": cleaned.get("tier") or "supporter",
        "pledged_cents": cleaned.get("pledged_cents") or 0,
        "received_cents": 0,
        "starts_on": start.isoformat() if start else None,
        "ends_on": finish.isoformat() if finish else None,
        "status": "prospect",
    }
    return _SPONSORS.create(conn, row, actor, now, unique_field="code")


set_sponsor_status = status_setter(
    "sponsors", "sponsor", get_sponsor, SPONSOR_STATUSES, SPONSOR_TRANSITIONS
)


def receive_sponsorship(
    conn: Conn,
    sponsor_id: int,
    *,
    actor: str,
    amount_cents: int,
    now: Stamp = None,
) -> Sponsor:
    """Record money received against the pledge."""
    if isinstance(amount_cents, bool) or not isinstance(amount_cents, int):
        raise conflict("sponsor_amount_invalid", "amount must be integer cents")
    if amount_cents <= 0:
        raise conflict("sponsor_amount_required", "a receipt needs an amount")
    with mutation(conn, actor, now) as (_actor, stamp):
        sponsor = get_sponsor(conn, sponsor_id)
        if sponsor.status in ("completed", "lapsed"):
            raise conflict("sponsor_closed", "sponsor is not receiving money")
        if amount_cents > sponsor.outstanding_cents and sponsor.pledged_cents > 0:
            raise conflict("sponsor_overreceived", "receipt exceeds the pledge")
        update_row(
            conn,
            "sponsors",
            sponsor_id,
            {
                "received_cents": sponsor.received_cents + amount_cents,
                "updated_at": stamp,
            },
        )
        return get_sponsor(conn, sponsor_id)


BENEFIT_STATUSES = ("promised", "delivered", "waived")
BENEFIT_TRANSITIONS = {
    "promised": ("delivered", "waived"),
    "delivered": (),
    "waived": ("promised",),
}


@dataclass(frozen=True)
class SponsorBenefit(TimestampedRecord):
    sponsor_id: int
    production_id: int | None
    benefit: str
    due_on: str | None
    delivered_on: str | None
    status: str
    notes: str


_BENEFITS = Family("sponsor_benefits", SponsorBenefit, "sponsor_benefit")
_BENEFIT_SPECS: dict[str, FieldSpec] = {
    "benefit": ("text", 200),
    "notes": ("optional_text", 500),
}
get_benefit = _BENEFITS.get
update_benefit = _BENEFITS.updater(_BENEFIT_SPECS)
list_benefits = _BENEFITS.child_lister(get_sponsor, "sponsor_id", "due_on", BENEFIT_STATUSES)


def promise_benefit(
    conn: Conn,
    sponsor_id: int,
    *,
    actor: str,
    due_on: str | None = None,
    production_id: int | None = None,
    now: Stamp = None,
    **values: Any,
) -> SponsorBenefit:
    """Promise a benefit against a live sponsorship."""
    cleaned = clean_fields(values, _BENEFIT_SPECS, partial=False)
    require_present(cleaned, "sponsor_benefit", "benefit")
    if production_id is not None:
        get_production(conn, production_id)
    sponsor = get_sponsor(conn, sponsor_id)
    if sponsor.status in ("completed", "lapsed"):
        raise conflict("sponsor_closed", "sponsor takes no new benefits")
    row = {
        **cleaned,
        "sponsor_id": sponsor_id,
        "production_id": production_id,
        "due_on": parse_date("due_on", due_on).isoformat() if due_on else None,
        "status": "promised",
    }
    return _BENEFITS.create(conn, row, actor, now)


def tier_summary(conn: Conn) -> list[dict[str, Any]]:
    """Pledged and received money per sponsor tier."""
    return query_dicts(
        conn,
        """
        SELECT tier, COUNT(*) AS sponsors,
               SUM(pledged_cents) AS pledged_cents,
               SUM(received_cents) AS received_cents,
               SUM(pledged_cents - received_cents) AS outstanding_cents
        FROM sponsors
        WHERE status NOT IN ('lapsed',)
        GROUP BY tier ORDER BY pledged_cents DESC, tier
        """,
    )


def benefits_due(conn: Conn, *, as_of: str) -> list[dict[str, Any]]:
    """Promised benefits due on or before a date, undelivered."""
    day = parse_date("as_of", as_of).isoformat()
    return query_dicts(
        conn,
        """
        SELECT b.id AS benefit_id, s.name AS sponsor_name,
               b.benefit, b.due_on, b.status
        FROM sponsor_benefits b
        JOIN sponsors s ON s.id = b.sponsor_id
        WHERE b.status = 'promised'
          AND b.due_on IS NOT NULL AND b.due_on <= ?
        ORDER BY b.due_on, s.name
        """,
        (day,),
    )


set_benefit_status = status_setter(
    "sponsor_benefits",
    "sponsor_benefit",
    get_benefit,
    BENEFIT_STATUSES,
    BENEFIT_TRANSITIONS,
)
