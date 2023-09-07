"""Audience: patrons, memberships, group and access bookings.

Consent is explicit per channel and defaults to no: a
patron only appears on a mailing export for a channel
they opted into, and withdrawing consent is an ordinary
update that takes effect immediately.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from promptbook.errors import conflict
from promptbook.family import Family, TimestampedRecord
from promptbook.performances import get_performance
from promptbook.productions import get_production
from promptbook.store import Conn, Stamp, query_dicts
from promptbook.timeutil import parse_date, parse_window
from promptbook.transitions import status_setter
from promptbook.validation import FieldSpec, clean_fields, require_present

PATRON_KINDS = ("individual", "member", "educator", "press", "sponsor")


@dataclass(frozen=True)
class Patron(TimestampedRecord):
    code: str
    name: str
    email: str
    phone: str
    kind: str
    consent_email: int
    consent_post: int
    notes: str
    active: int


_PATRONS = Family("patrons", Patron, "patron")
_PATRON_SPECS: dict[str, FieldSpec] = {
    "code": ("code", 32),
    "name": ("text", 160),
    "email": ("optional_text", 160),
    "phone": ("optional_text", 40),
    "kind": ("choice", PATRON_KINDS),
    "consent_email": ("flag", None),
    "consent_post": ("flag", None),
    "notes": ("optional_text", 500),
}

create_patron = _PATRONS.creator(
    _PATRON_SPECS,
    "code",
    "name",
    defaults={"kind": "individual", "consent_email": 0, "consent_post": 0},
    unique_field="code",
)
get_patron = _PATRONS.get
list_patrons = _PATRONS.lister("name", "kind", PATRON_KINDS)
update_patron = _PATRONS.updater(_PATRON_SPECS, unique_field="code")
set_patron_active = _PATRONS.active


def mailing_list(conn: Conn, *, channel: str) -> list[dict[str, Any]]:
    """Active patrons who consented to one channel."""
    column = {"email": "consent_email", "post": "consent_post"}.get(channel)
    if column is None:
        raise conflict("mailing_channel_invalid", "channel must be email or post")
    return query_dicts(
        conn,
        f"""
        SELECT id AS patron_id, code, name, email, phone
        FROM patrons
        WHERE active = 1 AND {column} = 1
        ORDER BY name, code
        """,
    )


MEMBERSHIP_TIERS = ("friend", "patron", "benefactor", "concession")
MEMBERSHIP_STATUSES = ("active", "lapsed", "cancelled")
MEMBERSHIP_TRANSITIONS = {
    "active": ("lapsed", "cancelled"),
    "lapsed": ("active", "cancelled"),
    "cancelled": (),
}


@dataclass(frozen=True)
class Membership(TimestampedRecord):
    patron_id: int
    tier: str
    starts_on: str
    ends_on: str
    fee_cents: int
    status: str
    notes: str


_MEMBERSHIPS = Family("memberships", Membership, "membership")
_MEMBERSHIP_SPECS: dict[str, FieldSpec] = {
    "tier": ("choice", MEMBERSHIP_TIERS),
    "fee_cents": ("money_cents", (0, 2_000_000_000, False)),
    "notes": ("optional_text", 500),
}
get_membership = _MEMBERSHIPS.get
update_membership = _MEMBERSHIPS.updater(_MEMBERSHIP_SPECS)
list_memberships = _MEMBERSHIPS.child_lister(
    get_patron, "patron_id", "starts_on", status_choices=MEMBERSHIP_STATUSES
)
set_membership_status = status_setter(
    "memberships",
    "membership",
    get_membership,
    MEMBERSHIP_STATUSES,
    MEMBERSHIP_TRANSITIONS,
)


def create_membership(
    conn: Conn,
    patron_id: int,
    *,
    actor: str,
    starts_on: str,
    ends_on: str,
    now: Stamp = None,
    **values: Any,
) -> Membership:
    patron = get_patron(conn, patron_id)
    if not patron.active:
        raise conflict("patron_inactive", "an inactive patron takes no membership")
    start, end = parse_window(starts_on, ends_on)
    cleaned = clean_fields(values, _MEMBERSHIP_SPECS, partial=False)
    tier = cleaned.get("tier") or "friend"
    overlap = conn.execute(
        "SELECT id FROM memberships WHERE patron_id = ? AND tier = ?"
        " AND status = 'active' AND starts_on <= ? AND ends_on >= ?",
        (patron_id, tier, end.isoformat(), start.isoformat()),
    ).fetchone()
    if overlap is not None:
        raise conflict("membership_overlap", "patron already holds that tier then")
    row = {
        **cleaned,
        "patron_id": patron_id,
        "tier": tier,
        "starts_on": start.isoformat(),
        "ends_on": end.isoformat(),
        "fee_cents": cleaned.get("fee_cents") or 0,
        "status": "active",
    }
    return _MEMBERSHIPS.create(conn, row, actor, now)


def expiring_memberships(conn: Conn, *, as_of: str, days: int = 30) -> list[dict[str, Any]]:
    """Active memberships ending within a window, soonest first."""
    if isinstance(days, bool) or not isinstance(days, int) or not 0 <= days <= 365:
        raise conflict("expiry_window_invalid", "days must be between 0 and 365")
    day = parse_date("as_of", as_of).isoformat()
    return query_dicts(
        conn,
        """
        SELECT m.id AS membership_id, p.name AS patron_name, m.tier,
               m.ends_on, m.fee_cents,
               CAST(julianday(m.ends_on) - julianday(?) AS INTEGER) AS days_left
        FROM memberships m
        JOIN patrons p ON p.id = m.patron_id
        WHERE m.status = 'active'
          AND m.ends_on BETWEEN ? AND date(?, '+' || ? || ' days')
        ORDER BY m.ends_on, p.name
        """,
        (day, day, day, days),
    )


GROUP_STATUSES = ("held", "confirmed", "released", "cancelled")
GROUP_TRANSITIONS = {
    "held": ("confirmed", "released", "cancelled"),
    "confirmed": ("released", "cancelled"),
    "released": (),
    "cancelled": (),
}


@dataclass(frozen=True)
class GroupBooking(TimestampedRecord):
    performance_id: int
    patron_id: int | None
    organiser: str
    seats: int
    deposit_cents: int
    status: str
    notes: str


_GROUPS = Family("group_bookings", GroupBooking, "group_booking")
_GROUP_SPECS: dict[str, FieldSpec] = {
    "organiser": ("text", 160),
    "seats": ("int", (1, 100000, False)),
    "deposit_cents": ("money_cents", (0, 2_000_000_000, False)),
    "notes": ("optional_text", 500),
}
get_group_booking = _GROUPS.get
update_group_booking = _GROUPS.updater(_GROUP_SPECS)
list_group_bookings = _GROUPS.child_lister(
    get_performance, "performance_id", "id", status_choices=GROUP_STATUSES
)


def _seats_taken(conn: Conn, performance_id: int) -> int:
    row = conn.execute(
        """
        SELECT
          (SELECT COALESCE(SUM(quantity), 0) FROM ticket_sales
           WHERE performance_id = ? AND status = 'confirmed')
          + (SELECT COALESCE(SUM(seats), 0) FROM group_bookings
             WHERE performance_id = ?
               AND status IN ('held', 'confirmed'))
          + (SELECT COALESCE(SUM(seats + companion_seats), 0)
             FROM access_bookings
             WHERE performance_id = ?
               AND status IN ('requested', 'confirmed'))
        """,
        (performance_id, performance_id, performance_id),
    ).fetchone()
    return int(row[0])


def create_group_booking(
    conn: Conn,
    performance_id: int,
    *,
    actor: str,
    patron_id: int | None = None,
    now: Stamp = None,
    **values: Any,
) -> GroupBooking:
    performance = get_performance(conn, performance_id)
    if performance.status in ("cancelled", "completed"):
        raise conflict("performance_closed", "that performance takes no group bookings")
    if patron_id is not None:
        get_patron(conn, patron_id)
    cleaned = clean_fields(values, _GROUP_SPECS, partial=False)
    require_present(cleaned, "group_booking", "organiser")
    seats = cleaned.get("seats") or 0
    if seats < 8:
        raise conflict("group_too_small", "a group booking needs at least eight seats")
    if _seats_taken(conn, performance_id) + seats > performance.capacity:
        raise conflict("group_over_capacity", "group seats exceed remaining capacity")
    row = {
        **cleaned,
        "performance_id": performance_id,
        "patron_id": patron_id,
        "deposit_cents": cleaned.get("deposit_cents") or 0,
        "status": "held",
    }
    return _GROUPS.create(conn, row, actor, now)


set_group_booking_status = status_setter(
    "group_bookings", "group_booking", get_group_booking, GROUP_STATUSES, GROUP_TRANSITIONS
)

ACCESS_KINDS = ("wheelchair", "captioned", "audio_described", "relaxed", "signed")
ACCESS_STATUSES = ("requested", "confirmed", "cancelled")
ACCESS_TRANSITIONS = {
    "requested": ("confirmed", "cancelled"),
    "confirmed": ("cancelled",),
    "cancelled": (),
}


@dataclass(frozen=True)
class AccessBooking(TimestampedRecord):
    performance_id: int
    patron_id: int | None
    kind: str
    seats: int
    companion_seats: int
    status: str
    notes: str


_ACCESS = Family("access_bookings", AccessBooking, "access_booking")
_ACCESS_SPECS: dict[str, FieldSpec] = {
    "kind": ("choice", ACCESS_KINDS),
    "seats": ("int", (1, 1000, False)),
    "companion_seats": ("int", (0, 1000, False)),
    "notes": ("optional_text", 500),
}
get_access_booking = _ACCESS.get
update_access_booking = _ACCESS.updater(_ACCESS_SPECS)
list_access_bookings = _ACCESS.child_lister(
    get_performance, "performance_id", "id", status_choices=ACCESS_STATUSES
)
set_access_booking_status = status_setter(
    "access_bookings",
    "access_booking",
    get_access_booking,
    ACCESS_STATUSES,
    ACCESS_TRANSITIONS,
)


def create_access_booking(
    conn: Conn,
    performance_id: int,
    *,
    actor: str,
    patron_id: int | None = None,
    now: Stamp = None,
    **values: Any,
) -> AccessBooking:
    performance = get_performance(conn, performance_id)
    if performance.status in ("cancelled", "completed"):
        raise conflict("performance_closed", "that performance takes no access bookings")
    if patron_id is not None:
        get_patron(conn, patron_id)
    cleaned = clean_fields(values, _ACCESS_SPECS, partial=False)
    require_present(cleaned, "access_booking", "kind")
    seats = cleaned.get("seats") or 1
    companions = cleaned.get("companion_seats") or 0
    if companions > seats:
        raise conflict(
            "access_companions", "companion seats cannot outnumber access seats"
        )
    if _seats_taken(conn, performance_id) + seats + companions > performance.capacity:
        raise conflict("access_over_capacity", "access seats exceed remaining capacity")
    row = {
        **cleaned,
        "performance_id": performance_id,
        "patron_id": patron_id,
        "seats": seats,
        "companion_seats": companions,
        "status": "requested",
    }
    return _ACCESS.create(conn, row, actor, now)


def house_summary(conn: Conn, performance_id: int) -> dict[str, Any]:
    """Capacity, seats taken by channel, and headroom."""
    performance = get_performance(conn, performance_id)
    taken = _seats_taken(conn, performance_id)
    return {
        "performance_id": performance_id,
        "capacity": performance.capacity,
        "seats_taken": taken,
        "seats_free": performance.capacity - taken,
        "status": performance.status,
    }


@dataclass(frozen=True)
class Survey(TimestampedRecord):
    production_id: int
    patron_id: int | None
    submitted_on: str
    rating: int
    recommend: int
    comments: str


_SURVEYS = Family("surveys", Survey, "survey")
_SURVEY_SPECS: dict[str, FieldSpec] = {
    "rating": ("int", (1, 5, False)),
    "recommend": ("flag", None),
    "comments": ("optional_text", 1000),
}
get_survey = _SURVEYS.get
update_survey = _SURVEYS.updater(_SURVEY_SPECS)


def create_survey(
    conn: Conn,
    production_id: int,
    *,
    actor: str,
    submitted_on: str,
    patron_id: int | None = None,
    now: Stamp = None,
    **values: Any,
) -> Survey:
    get_production(conn, production_id)
    if patron_id is not None:
        get_patron(conn, patron_id)
    cleaned = clean_fields(values, _SURVEY_SPECS, partial=False)
    require_present(cleaned, "survey", "rating")
    row = {
        **cleaned,
        "production_id": production_id,
        "patron_id": patron_id,
        "submitted_on": parse_date("submitted_on", submitted_on).isoformat(),
        "recommend": cleaned.get("recommend") or 0,
    }
    return _SURVEYS.create(conn, row, actor, now)


list_surveys = _SURVEYS.child_lister(get_production, "production_id", "submitted_on")


def survey_summary(conn: Conn, production_id: int) -> dict[str, Any]:
    """Response count, mean rating, and recommend share."""
    get_production(conn, production_id)
    row = conn.execute(
        """
        SELECT COUNT(*) AS responses,
               COALESCE(AVG(rating), 0) AS mean_rating,
               COALESCE(SUM(recommend), 0) AS recommends
        FROM surveys WHERE production_id = ?
        """,
        (production_id,),
    ).fetchone()
    responses = int(row[0])
    return {
        "production_id": production_id,
        "responses": responses,
        "mean_rating": round(float(row[1]), 2),
        "recommend_percent": round(100 * int(row[2]) / responses, 1) if responses else 0.0,
    }


@dataclass(frozen=True)
class MailingList(TimestampedRecord):
    code: str
    name: str
    description: str
    notes: str
    active: int


_LISTS = Family("mailing_lists", MailingList, "mailing_list")
_LIST_SPECS: dict[str, FieldSpec] = {
    "code": ("code", 32),
    "name": ("text", 160),
    "description": ("optional_text", 500),
    "notes": ("optional_text", 500),
}
create_mailing_list = _LISTS.creator(
    _LIST_SPECS, "code", "name", unique_field="code"
)
get_mailing_list = _LISTS.get
list_mailing_lists = _LISTS.lister("code")
update_mailing_list = _LISTS.updater(_LIST_SPECS, unique_field="code")
set_mailing_list_active = _LISTS.active

SUBSCRIPTION_STATUSES = ("subscribed", "unsubscribed")
SUBSCRIPTION_TRANSITIONS = {
    "subscribed": ("unsubscribed",),
    "unsubscribed": ("subscribed",),
}


@dataclass(frozen=True)
class ListSubscription(TimestampedRecord):
    list_id: int
    patron_id: int
    status: str
    subscribed_on: str
    notes: str


_SUBSCRIPTIONS = Family("list_subscriptions", ListSubscription, "list_subscription")
_SUBSCRIPTION_SPECS: dict[str, FieldSpec] = {"notes": ("optional_text", 500)}
get_subscription = _SUBSCRIPTIONS.get
update_subscription = _SUBSCRIPTIONS.updater(_SUBSCRIPTION_SPECS)
list_subscriptions = _SUBSCRIPTIONS.child_lister(
    get_mailing_list, "list_id", "subscribed_on", status_choices=SUBSCRIPTION_STATUSES
)
set_subscription_status = status_setter(
    "list_subscriptions",
    "list_subscription",
    get_subscription,
    SUBSCRIPTION_STATUSES,
    SUBSCRIPTION_TRANSITIONS,
)


def create_subscription(
    conn: Conn,
    list_id: int,
    *,
    actor: str,
    patron_id: int,
    subscribed_on: str,
    now: Stamp = None,
    **values: Any,
) -> ListSubscription:
    mailing = get_mailing_list(conn, list_id)
    patron = get_patron(conn, patron_id)
    if not mailing.active or not patron.active:
        raise conflict("subscription_inactive", "list and patron must both be active")
    if not patron.consent_email:
        raise conflict("subscription_no_consent", "patron has not consented to email")
    existing = conn.execute(
        "SELECT id FROM list_subscriptions WHERE list_id = ? AND patron_id = ?"
        " AND status = 'subscribed'",
        (list_id, patron_id),
    ).fetchone()
    if existing is not None:
        raise conflict("subscription_exists", "patron already subscribes to that list")
    cleaned = clean_fields(values, _SUBSCRIPTION_SPECS, partial=False)
    row = {
        **cleaned,
        "list_id": list_id,
        "patron_id": patron_id,
        "status": "subscribed",
        "subscribed_on": parse_date("subscribed_on", subscribed_on).isoformat(),
    }
    return _SUBSCRIPTIONS.create(conn, row, actor, now)
