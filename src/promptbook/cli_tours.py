"""CLI leaves for touring families."""

from __future__ import annotations

from promptbook import tours
from promptbook.cli_core import require_conn as _conn
from promptbook.cli_register import child_leaves, id_report_leaf
from promptbook.cli_specs import CODE, ID_ARGS, NAME, NOTES, ArgSpec, Leaf

_TOUR: tuple[ArgSpec, ...] = (CODE, NAME, NOTES)

TOUR_LEAVES: tuple[Leaf, ...] = child_leaves(
    entity="tour",
    specs=_TOUR,
    creator=tours.create_tour,
    lister=tours.list_tours,
    getter=tours.get_tour,
    updater=tours.update_tour,
    statuses=tours.STATUSES,
    setter=tours.set_tour_status,
    list_fields=("id", "code", "name", "status", "starts_on"),
    add_specs=(("starts_on", "text", None), ("ends_on", "text", None)),
    add_required=("code", "name"),
    extra=(
        id_report_leaf(
            "settlement",
            "settlement per stop",
            tours.tour_settlement,
            ("stop_id", "city", "guarantee_cents", "split_cents", "due_cents"),
        ),
        (
            "costs",
            "tour costs and net",
            lambda a, c: tours.tour_costs(_conn(c), a.id),
            ID_ARGS,
        ),
    ),
)
