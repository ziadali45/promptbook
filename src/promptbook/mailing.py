"""Audience surveys and mailing lists with consent.

A subscription requires an active list, an active patron,
and recorded email consent; split from the patron and
booking register in audience.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from promptbook.audience import get_patron
from promptbook.errors import conflict
from promptbook.family import Family, TimestampedRecord
from promptbook.productions import get_production
from promptbook.store import Conn, Stamp
from promptbook.timeutil import parse_date
from promptbook.transitions import status_setter
from promptbook.validation import FieldSpec, clean_fields, require_present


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
create_mailing_list = _LISTS.creator(_LIST_SPECS, "code", "name", unique_field="code")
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
