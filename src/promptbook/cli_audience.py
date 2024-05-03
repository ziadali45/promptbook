"""CLI leaves for audience families."""

from __future__ import annotations

from promptbook import access_bookings, audience, mailing
from promptbook.cli_core import list_result
from promptbook.cli_core import require_conn as _conn
from promptbook.cli_register import child_leaves, register_family_leaves
from promptbook.cli_specs import CODE, NAME, NOTES, ArgSpec, Leaf, args_with, defaulted

_PATRON: tuple[ArgSpec, ...] = (
    CODE,
    NAME,
    ("email", "text", None),
    ("phone", "text", None),
    ("kind", "choice", audience.PATRON_KINDS),
    ("consent_email", "flag", None),
    ("consent_post", "flag", None),
    NOTES,
)


PATRON_LEAVES: tuple[Leaf, ...] = register_family_leaves(
    entity="patron",
    specs=_PATRON,
    creator=audience.create_patron,
    lister=audience.list_patrons,
    getter=audience.get_patron,
    updater=audience.update_patron,
    set_active=audience.set_patron_active,
    list_fields=("id", "code", "name", "kind", "consent_email", "active"),
    add_required=("code", "name"),
    choice_field="kind",
    choice_values=audience.PATRON_KINDS,
    extra=(
        (
            "mailing",
            "consented mailing list for a channel",
            lambda a, c: list_result(
                audience.mailing_list(_conn(c), channel=a.channel),
                ("patron_id", "code", "name", "email", "phone"),
            ),
            args_with((("channel", "choice", ("email", "post")),), required=("channel",)),
        ),
    ),
)


_MEMBERSHIP: tuple[ArgSpec, ...] = (
    ("tier", "choice", audience.MEMBERSHIP_TIERS),
    ("fee_cents", "text", None),
    NOTES,
)

MEMBERSHIP_LEAVES: tuple[Leaf, ...] = child_leaves(
    entity="membership",
    specs=_MEMBERSHIP,
    creator=audience.create_membership,
    lister=audience.list_memberships,
    getter=audience.get_membership,
    updater=audience.update_membership,
    statuses=audience.MEMBERSHIP_STATUSES,
    setter=audience.set_membership_status,
    list_fields=("id", "tier", "starts_on", "ends_on", "fee_cents", "status"),
    add_specs=(("starts_on", "text", None), ("ends_on", "text", None)),
    add_required=("starts_on", "ends_on"),
    extra=(
        (
            "expiring",
            "memberships expiring soon",
            lambda a, c: list_result(
                audience.expiring_memberships(_conn(c), as_of=a.as_of, days=defaulted(a.days, 30)),
                ("membership_id", "patron_name", "tier", "ends_on", "days_left"),
            ),
            args_with(
                (("as_of", "text", None), ("days", "int", None)),
                required=("as_of",),
            ),
        ),
    ),
)


_GROUP: tuple[ArgSpec, ...] = (
    ("organiser", "text", None),
    ("seats", "int", None),
    ("deposit_cents", "text", None),
    NOTES,
)

GROUP_LEAVES: tuple[Leaf, ...] = child_leaves(
    entity="group booking",
    specs=_GROUP,
    creator=audience.create_group_booking,
    lister=audience.list_group_bookings,
    getter=audience.get_group_booking,
    updater=audience.update_group_booking,
    statuses=audience.GROUP_STATUSES,
    setter=audience.set_group_booking_status,
    list_fields=("id", "organiser", "seats", "deposit_cents", "status"),
    add_specs=(("patron_id", "int", None),),
    add_required=("organiser", "seats"),
    extra=(
        (
            "house",
            "house capacity summary",
            lambda a, c: audience.house_summary(_conn(c), a.id),
            args_with((("id", "int", None),), required=("id",)),
        ),
    ),
)


_ACCESS: tuple[ArgSpec, ...] = (
    ("kind", "choice", access_bookings.ACCESS_KINDS),
    ("seats", "int", None),
    ("companion_seats", "int", None),
    NOTES,
)

ACCESS_LEAVES: tuple[Leaf, ...] = child_leaves(
    entity="access booking",
    specs=_ACCESS,
    creator=access_bookings.create_access_booking,
    lister=access_bookings.list_access_bookings,
    getter=access_bookings.get_access_booking,
    updater=access_bookings.update_access_booking,
    statuses=access_bookings.ACCESS_STATUSES,
    setter=access_bookings.set_access_booking_status,
    list_fields=("id", "kind", "seats", "companion_seats", "status"),
    add_specs=(("patron_id", "int", None),),
    add_required=("kind",),
)


_SURVEY: tuple[ArgSpec, ...] = (
    ("rating", "int", None),
    ("recommend", "flag", None),
    ("comments", "text", None),
)

SURVEY_LEAVES: tuple[Leaf, ...] = child_leaves(
    entity="survey",
    specs=_SURVEY,
    creator=mailing.create_survey,
    lister=mailing.list_surveys,
    getter=mailing.get_survey,
    updater=mailing.update_survey,
    statuses=(),
    setter=None,
    list_fields=("id", "submitted_on", "rating", "recommend"),
    add_specs=(("submitted_on", "text", None), ("patron_id", "int", None)),
    add_required=("submitted_on", "rating"),
    extra=(
        (
            "summary",
            "survey summary for a production",
            lambda a, c: mailing.survey_summary(_conn(c), a.id),
            args_with((("id", "int", None),), required=("id",)),
        ),
    ),
)


_LIST: tuple[ArgSpec, ...] = (
    CODE,
    NAME,
    ("description", "text", None),
    NOTES,
)

MAILING_LIST_LEAVES: tuple[Leaf, ...] = register_family_leaves(
    entity="mailing list",
    specs=_LIST,
    creator=mailing.create_mailing_list,
    lister=mailing.list_mailing_lists,
    getter=mailing.get_mailing_list,
    updater=mailing.update_mailing_list,
    set_active=mailing.set_mailing_list_active,
    list_fields=("id", "code", "name", "active"),
    add_required=("code", "name"),
)

SUBSCRIPTION_LEAVES: tuple[Leaf, ...] = child_leaves(
    entity="list subscription",
    specs=(NOTES,),
    creator=mailing.create_subscription,
    lister=mailing.list_subscriptions,
    getter=mailing.get_subscription,
    updater=mailing.update_subscription,
    statuses=mailing.SUBSCRIPTION_STATUSES,
    setter=mailing.set_subscription_status,
    list_fields=("id", "patron_id", "status", "subscribed_on"),
    add_specs=(("patron_id", "int", None), ("subscribed_on", "text", None)),
    add_required=("patron_id", "subscribed_on"),
)
