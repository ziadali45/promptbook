"""CLI leaves for gala events and auction lots."""

from __future__ import annotations

from promptbook import gala
from promptbook.cli_register import child_leaves, stateful_leaves
from promptbook.cli_report_leaves import action_leaf, plain_report_leaf
from promptbook.cli_specs import CODE, NOTES, ArgSpec, Leaf

_EVENT: tuple[ArgSpec, ...] = (
    CODE,
    ("title", "text", None),
    ("target_cents", "text", None),
    NOTES,
)

EVENT_LEAVES: tuple[Leaf, ...] = stateful_leaves(
    entity="gala event",
    specs=_EVENT,
    creator=gala.plan_event,
    lister=gala.list_events,
    getter=gala.get_event,
    updater=gala.update_event,
    statuses=gala.EVENT_STATUSES,
    setter=gala.set_event_status,
    list_fields=("id", "code", "title", "event_on", "target_cents", "raised_cents", "status"),
    add_specs=(
        ("venue_id", "int", None),
        ("production_id", "int", None),
        ("event_on", "text", None),
    ),
    add_required=("code", "title", "event_on"),
    extra=(
        plain_report_leaf(
            "progress",
            "gala target progress",
            gala.event_progress,
            ("event_id", "code", "event_on", "target_cents", "raised_cents", "sold_lots"),
        ),
    ),
)
