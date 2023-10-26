"""Front of house: ushers, incidents, lost property, merchandise.

Merchandise sales draw stock down in the same transaction
that records the sale, and a sale that would take stock
below zero is refused rather than clamped.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from promptbook.errors import conflict
from promptbook.family import Family, TimestampedRecord
from promptbook.people import get_person
from promptbook.performances import get_performance
from promptbook.store import Conn, Stamp, mutation, query_dicts, update_row
from promptbook.timeutil import parse_date, parse_time
from promptbook.transitions import status_setter
from promptbook.validation import FieldSpec, clean_fields, require_present

USHER_ROLES = ("usher", "door", "box_office", "cloakroom", "lead")
SHIFT_STATUSES = ("scheduled", "confirmed", "worked", "no_show", "cancelled")
SHIFT_TRANSITIONS = {
    "scheduled": ("confirmed", "cancelled"),
    "confirmed": ("worked", "no_show", "cancelled"),
    "worked": (),
    "no_show": (),
    "cancelled": (),
}


@dataclass(frozen=True)
class UsherShift(TimestampedRecord):
    performance_id: int
    person_id: int
    role: str
    starts_at: str
    ends_at: str
    status: str
    notes: str


_SHIFTS = Family("usher_shifts", UsherShift, "usher_shift")
_SHIFT_SPECS: dict[str, FieldSpec] = {
    "role": ("choice", USHER_ROLES),
    "notes": ("optional_text", 500),
}
get_shift = _SHIFTS.get
update_shift = _SHIFTS.updater(_SHIFT_SPECS)
list_shifts = _SHIFTS.child_lister(
    get_performance, "performance_id", "starts_at", status_choices=SHIFT_STATUSES
)
set_shift_status = status_setter(
    "usher_shifts", "usher_shift", get_shift, SHIFT_STATUSES, SHIFT_TRANSITIONS
)


def create_shift(
    conn: Conn,
    performance_id: int,
    *,
    actor: str,
    person_id: int,
    starts_at: str,
    ends_at: str,
    now: Stamp = None,
    **values: Any,
) -> UsherShift:
    performance = get_performance(conn, performance_id)
    person = get_person(conn, person_id)
    if performance.status in ("cancelled", "completed"):
        raise conflict("performance_closed", "that performance takes no usher shifts")
    if not person.active:
        raise conflict("person_inactive", "an inactive person takes no shifts")
    start, end = parse_time("starts_at", starts_at), parse_time("ends_at", ends_at)
    if end <= start:
        raise conflict("shift_times_inverted", "ends_at must follow starts_at")
    clash = conn.execute(
        "SELECT id FROM usher_shifts WHERE performance_id = ? AND person_id = ?"
        " AND status IN ('scheduled', 'confirmed') AND starts_at < ? AND ends_at > ?",
        (performance_id, person_id, end, start),
    ).fetchone()
    if clash is not None:
        raise conflict("shift_overlap", "person already holds a shift then")
    cleaned = clean_fields(values, _SHIFT_SPECS, partial=False)
    row = {
        **cleaned,
        "performance_id": performance_id,
        "person_id": person_id,
        "role": cleaned.get("role") or "usher",
        "starts_at": start,
        "ends_at": end,
        "status": "scheduled",
    }
    return _SHIFTS.create(conn, row, actor, now)


INCIDENT_KINDS = ("medical", "disruption", "technical", "security", "other")
SEVERITIES = ("minor", "moderate", "serious")
INCIDENT_STATUSES = ("open", "reviewing", "closed")
INCIDENT_TRANSITIONS = {
    "open": ("reviewing", "closed"),
    "reviewing": ("open", "closed"),
    "closed": (),
}


@dataclass(frozen=True)
class HouseIncident(TimestampedRecord):
    performance_id: int | None
    reported_on: str
    kind: str
    severity: str
    description: str
    status: str
    notes: str


_INCIDENTS = Family("house_incidents", HouseIncident, "house_incident")
_INCIDENT_SPECS: dict[str, FieldSpec] = {
    "kind": ("choice", INCIDENT_KINDS),
    "severity": ("choice", SEVERITIES),
    "description": ("text", 1000),
    "notes": ("optional_text", 500),
}
get_incident = _INCIDENTS.get
update_incident = _INCIDENTS.updater(_INCIDENT_SPECS)
list_incidents = _INCIDENTS.lister("reported_on", {"status": INCIDENT_STATUSES}, active=False)
set_incident_status = status_setter(
    "house_incidents",
    "house_incident",
    get_incident,
    INCIDENT_STATUSES,
    INCIDENT_TRANSITIONS,
)


def create_incident(
    conn: Conn,
    *,
    actor: str,
    reported_on: str,
    performance_id: int | None = None,
    now: Stamp = None,
    **values: Any,
) -> HouseIncident:
    if performance_id is not None:
        get_performance(conn, performance_id)
    cleaned = clean_fields(values, _INCIDENT_SPECS, partial=False)
    require_present(cleaned, "house_incident", "kind", "description")
    row = {
        **cleaned,
        "performance_id": performance_id,
        "reported_on": parse_date("reported_on", reported_on).isoformat(),
        "severity": cleaned.get("severity") or "minor",
        "status": "open",
    }
    return _INCIDENTS.create(conn, row, actor, now)


def open_incidents(conn: Conn, *, as_of: str) -> list[dict[str, Any]]:
    """Unclosed incidents aged against a date, serious first."""
    day = parse_date("as_of", as_of).isoformat()
    return query_dicts(
        conn,
        """
        SELECT id AS incident_id, reported_on, kind, severity,
               description, status,
               CAST(julianday(?) - julianday(reported_on) AS INTEGER)
                   AS days_open
        FROM house_incidents
        WHERE status != 'closed'
        ORDER BY CASE severity WHEN 'serious' THEN 0
                 WHEN 'moderate' THEN 1 ELSE 2 END,
                 reported_on, id
        """,
        (day,),
    )


LOST_STATUSES = ("held", "claimed", "disposed", "donated")
LOST_TRANSITIONS = {
    "held": ("claimed", "disposed", "donated"),
    "claimed": (),
    "disposed": (),
    "donated": (),
}


@dataclass(frozen=True)
class LostProperty(TimestampedRecord):
    found_on: str
    description: str
    location: str
    status: str
    claimed_by: str
    notes: str


_LOST = Family("lost_property", LostProperty, "lost_property")
_LOST_SPECS: dict[str, FieldSpec] = {
    "description": ("text", 500),
    "location": ("optional_text", 160),
    "claimed_by": ("optional_text", 160),
    "notes": ("optional_text", 500),
}
get_lost_property = _LOST.get
update_lost_property = _LOST.updater(_LOST_SPECS)
list_lost_property = _LOST.lister("found_on", {"status": LOST_STATUSES}, active=False)


def create_lost_property(
    conn: Conn,
    *,
    actor: str,
    found_on: str,
    now: Stamp = None,
    **values: Any,
) -> LostProperty:
    cleaned = clean_fields(values, _LOST_SPECS, partial=False)
    require_present(cleaned, "lost_property", "description")
    row = {
        **cleaned,
        "found_on": parse_date("found_on", found_on).isoformat(),
        "status": "held",
    }
    return _LOST.create(conn, row, actor, now)


def _claim_guard(conn: Conn, item: LostProperty, target: str, extra: dict[str, Any]) -> None:
    claimant = str(extra.pop("claimed_by", None) or "").strip()
    if target == "claimed":
        if not claimant:
            raise conflict("lost_claimant_required", "a claim names who claimed the item")
        extra["claimed_by"] = claimant


set_lost_property_status = status_setter(
    "lost_property",
    "lost_property",
    get_lost_property,
    LOST_STATUSES,
    LOST_TRANSITIONS,
    guard=_claim_guard,
)


def stale_lost_property(conn: Conn, *, as_of: str, days: int = 90) -> list[dict[str, Any]]:
    """Held items older than a threshold, oldest first."""
    if isinstance(days, bool) or not isinstance(days, int) or not 0 <= days <= 3650:
        raise conflict("stale_window_invalid", "days must be between 0 and 3650")
    day = parse_date("as_of", as_of).isoformat()
    return query_dicts(
        conn,
        """
        SELECT id AS item_id, found_on, description, location,
               CAST(julianday(?) - julianday(found_on) AS INTEGER)
                   AS days_held
        FROM lost_property
        WHERE status = 'held'
          AND julianday(?) - julianday(found_on) >= ?
        ORDER BY found_on, id
        """,
        (day, day, days),
    )


@dataclass(frozen=True)
class Merchandise(TimestampedRecord):
    code: str
    name: str
    price_cents: int
    stock: int
    notes: str
    active: int


_MERCH = Family("merchandise", Merchandise, "merchandise")
_MERCH_SPECS: dict[str, FieldSpec] = {
    "code": ("code", 32),
    "name": ("text", 160),
    "price_cents": ("money_cents", (0, 10_000_000, False)),
    "stock": ("int", (0, 1_000_000, False)),
    "notes": ("optional_text", 500),
}
create_merchandise = _MERCH.creator(
    _MERCH_SPECS,
    "code",
    "name",
    defaults={"price_cents": 0, "stock": 0},
    unique_field="code",
)
get_merchandise = _MERCH.get
list_merchandise = _MERCH.lister("code")
update_merchandise = _MERCH.updater(_MERCH_SPECS, unique_field="code")
set_merchandise_active = _MERCH.active

MERCH_CHANNELS = ("foyer", "online", "tour", "other")


@dataclass(frozen=True)
class MerchSale(TimestampedRecord):
    merchandise_id: int
    performance_id: int | None
    sold_on: str
    quantity: int
    unit_price_cents: int
    total_cents: int
    channel: str
    notes: str


_SALES = Family("merch_sales", MerchSale, "merch_sale")
_SALE_SPECS: dict[str, FieldSpec] = {
    "quantity": ("int", (1, 100000, False)),
    "channel": ("choice", MERCH_CHANNELS),
    "notes": ("optional_text", 500),
}
get_merch_sale = _SALES.get
update_merch_sale = _SALES.updater(
    {"channel": ("choice", MERCH_CHANNELS), "notes": ("optional_text", 500)}
)
list_merch_sales = _SALES.child_lister(get_merchandise, "merchandise_id", "sold_on")


def sell_merchandise(
    conn: Conn,
    merchandise_id: int,
    *,
    actor: str,
    sold_on: str,
    performance_id: int | None = None,
    now: Stamp = None,
    **values: Any,
) -> MerchSale:
    if performance_id is not None:
        get_performance(conn, performance_id)
    cleaned = clean_fields(values, _SALE_SPECS, partial=False)
    quantity = cleaned.get("quantity") or 1
    with mutation(conn, actor, now) as (_actor, stamp):
        item = get_merchandise(conn, merchandise_id)
        if not item.active:
            raise conflict("merchandise_inactive", "inactive merchandise cannot be sold")
        if quantity > item.stock:
            raise conflict("merchandise_out_of_stock", "sale exceeds stock on hand")
        update_row(
            conn,
            "merchandise",
            merchandise_id,
            {"stock": item.stock - quantity, "updated_at": stamp},
        )
        return _SALES.create(
            conn,
            {
                **cleaned,
                "merchandise_id": merchandise_id,
                "performance_id": performance_id,
                "sold_on": parse_date("sold_on", sold_on).isoformat(),
                "quantity": quantity,
                "unit_price_cents": item.price_cents,
                "total_cents": item.price_cents * quantity,
                "channel": cleaned.get("channel") or "foyer",
            },
            actor,
            now,
        )


def merch_summary(conn: Conn) -> list[dict[str, Any]]:
    """Units and revenue per merchandise line, best first."""
    return query_dicts(
        conn,
        """
        SELECT m.code, m.name, m.stock,
               COALESCE(SUM(s.quantity), 0) AS units_sold,
               COALESCE(SUM(s.total_cents), 0) AS revenue_cents
        FROM merchandise m LEFT JOIN merch_sales s ON s.merchandise_id = m.id
        GROUP BY m.id, m.code, m.name, m.stock ORDER BY revenue_cents DESC, m.code
        """,
    )
