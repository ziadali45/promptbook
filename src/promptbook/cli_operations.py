"""CLI leaves for workshops, enrolments, and literary work.

Split from the company leaves module as the family count
grew past the size cap; auditions, payroll, vouchers, and
insurance leaves stay in ``cli_company``.
"""

from __future__ import annotations

from promptbook import literary, media, search, workshops
from promptbook.cli_core import list_result, require_conn
from promptbook.cli_register import child_leaves, stateful_leaves
from promptbook.cli_report_leaves import (
    as_of_report_leaf,
    plain_report_leaf,
    window_report_leaf,
)
from promptbook.cli_specs import CODE, NAME, NOTES, ArgSpec, Leaf, args_with

_WORKSHOP: tuple[ArgSpec, ...] = (
    CODE,
    ("title", "text", None),
    ("facilitator", "text", None),
    ("capacity", "int", None),
    ("fee_cents", "text", None),
    NOTES,
)

WORKSHOP_LEAVES: tuple[Leaf, ...] = stateful_leaves(
    entity="workshop",
    specs=_WORKSHOP,
    creator=workshops.create_workshop,
    lister=workshops.list_workshops,
    getter=workshops.get_workshop,
    updater=workshops.update_workshop,
    statuses=workshops.WORKSHOP_STATUSES,
    setter=workshops.set_workshop_status,
    list_fields=("id", "code", "title", "session_on", "capacity", "status"),
    add_specs=(
        ("session_on", "text", None),
        ("starts_at", "text", None),
        ("ends_at", "text", None),
        ("production_id", "int", None),
    ),
    add_required=("code", "title", "session_on", "starts_at", "ends_at"),
    extra=(
        window_report_leaf(
            "summary",
            "workshop places and income",
            workshops.workshop_summary,
            ("workshop_id", "code", "session_on", "booked_places", "paid_cents"),
        ),
        window_report_leaf(
            "facilitators",
            "facilitator session load",
            workshops.facilitator_load,
            ("facilitator", "sessions", "booked_places", "paid_cents"),
        ),
    ),
)


_ENROLMENT: tuple[ArgSpec, ...] = (
    NAME,
    ("email", "text", None),
    ("places", "int", None),
    ("paid_cents", "text", None),
    NOTES,
)

ENROLMENT_LEAVES: tuple[Leaf, ...] = child_leaves(
    entity="workshop enrolment",
    specs=_ENROLMENT,
    creator=workshops.enrol,
    lister=workshops.list_enrolments,
    getter=workshops.get_enrolment,
    updater=workshops.update_enrolment,
    statuses=workshops.ENROLMENT_STATUSES,
    setter=workshops.set_enrolment_status,
    list_fields=("id", "name", "places", "paid_cents", "status"),
    add_required=("name",),
)
_SUBMISSION: tuple[ArgSpec, ...] = (
    CODE,
    ("title", "text", None),
    ("writer", "text", None),
    ("cast_size", "int", None),
    ("running_minutes", "int", None),
    NOTES,
)

SUBMISSION_LEAVES: tuple[Leaf, ...] = stateful_leaves(
    entity="script submission",
    specs=_SUBMISSION,
    creator=literary.log_submission,
    lister=literary.list_submissions,
    getter=literary.get_submission,
    updater=literary.update_submission,
    statuses=literary.SUBMISSION_STATUSES,
    setter=literary.set_submission_status,
    list_fields=("id", "code", "title", "writer", "submitted_on", "status"),
    add_specs=(("submitted_on", "text", None),),
    add_required=("code", "title", "writer", "submitted_on"),
    extra=(
        plain_report_leaf(
            "board",
            "submissions ranked by reader score",
            literary.submission_board,
            ("submission_id", "code", "title", "status", "reports", "mean_score"),
        ),
        as_of_report_leaf(
            "stale",
            "long-waiting submissions",
            lambda conn, as_of: literary.stale_submissions(conn, as_of=as_of),
            ("submission_id", "code", "title", "submitted_on", "status"),
        ),
    ),
)

_REPORT: tuple[ArgSpec, ...] = (
    ("reader", "text", None),
    ("score", "int", None),
    ("recommendation", "choice", literary.RECOMMENDATIONS),
    ("summary", "text", None),
    NOTES,
)

READER_REPORT_LEAVES: tuple[Leaf, ...] = child_leaves(
    entity="reader report",
    specs=_REPORT,
    creator=literary.add_report,
    lister=literary.list_reports,
    getter=literary.get_report,
    updater=literary.update_report,
    list_fields=("id", "reader", "reported_on", "score", "recommendation"),
    add_specs=(("reported_on", "text", None),),
    add_required=("reader", "reported_on"),
)


_MEDIA: tuple[ArgSpec, ...] = (
    CODE,
    ("kind", "choice", media.MEDIA_KINDS),
    ("title", "text", None),
    ("creator", "text", None),
    ("location", "text", None),
    NOTES,
)

MEDIA_ASSET_LEAVES: tuple[Leaf, ...] = stateful_leaves(
    entity="media asset",
    specs=_MEDIA,
    creator=media.create_asset,
    lister=media.list_assets,
    getter=media.get_asset,
    updater=media.update_asset,
    statuses=media.ASSET_STATUSES,
    setter=media.set_asset_status,
    list_fields=("id", "code", "kind", "title", "rights_until", "status"),
    add_specs=(
        ("production_id", "int", None),
        ("captured_on", "text", None),
        ("rights_until", "text", None),
    ),
    add_required=("code", "title"),
    extra=(
        as_of_report_leaf(
            "rights-expiring",
            "usage rights lapsing soon",
            media.rights_expiring,
            ("asset_id", "code", "kind", "rights_until", "days_left"),
        ),
        window_report_leaf(
            "usage-by-channel",
            "recorded uses per channel",
            media.usage_by_channel,
            ("channel", "uses", "assets", "campaigns"),
        ),
    ),
)

_USAGE: tuple[ArgSpec, ...] = (
    ("channel", "choice", media.USAGE_CHANNELS),
    ("campaign", "text", None),
    NOTES,
)

MEDIA_USAGE_LEAVES: tuple[Leaf, ...] = child_leaves(
    entity="media usage",
    specs=_USAGE,
    creator=media.record_usage,
    lister=media.list_usages,
    getter=media.get_usage,
    updater=media.update_usage,
    list_fields=("id", "channel", "used_on", "campaign"),
    add_specs=(("used_on", "text", None),),
    add_required=("channel", "used_on"),
)


SEARCH_LEAVES: tuple[Leaf, ...] = (
    (
        "registers",
        "search productions, people, venues, sponsors, vehicles, media",
        lambda a, c: list_result(
            search.search_registers(require_conn(c), a.term, limit=a.limit or 20),
            ("register", "id", "code", "label", "rank"),
        ),
        args_with((("term", "text", None), ("limit", "int", None)), required=("term",)),
    ),
    (
        "summary",
        "search hit counts per register",
        lambda a, c: list_result(
            search.search_summary(require_conn(c), a.term), ("register", "hits")
        ),
        args_with((("term", "text", None),), required=("term",)),
    ),
)
