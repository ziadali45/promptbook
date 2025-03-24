"""CLI leaves for special effects and safety checks."""

from __future__ import annotations

from promptbook import effects
from promptbook.cli_register import stateful_leaves
from promptbook.cli_report_leaves import action_leaf, plain_report_leaf
from promptbook.cli_specs import CODE, NOTES, ArgSpec, Leaf

_EFFECT: tuple[ArgSpec, ...] = (
    CODE,
    ("name", "text", None),
    ("kind", "choice", effects.EFFECT_KINDS),
    ("operator_name", "text", None),
    ("unit_cost_cents", "text", None),
    NOTES,
)

EFFECT_LEAVES: tuple[Leaf, ...] = stateful_leaves(
    entity="special effect",
    specs=_EFFECT,
    creator=effects.plan_effect,
    lister=effects.list_effects,
    getter=effects.get_effect,
    updater=effects.update_effect,
    statuses=effects.EFFECT_STATUSES,
    setter=effects.set_effect_status,
    list_fields=("id", "code", "name", "kind", "fired_count", "spent_cents", "status"),
    add_specs=(("production_id", "int", None), ("licence_expires_on", "text", None)),
    add_required=("code", "name"),
    extra=(
        action_leaf(
            "fire",
            "fire an approved special effect",
            effects.fire_effect,
            (("fired_on", "text", None),),
        ),
        plain_report_leaf(
            "by-kind",
            "special effects grouped by kind",
            effects.effects_by_kind,
            ("kind", "effects", "approved", "firings", "spent_cents"),
        ),
    ),
)
