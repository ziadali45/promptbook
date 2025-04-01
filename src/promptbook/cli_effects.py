"""CLI leaves for special effects and safety checks."""

from __future__ import annotations

from promptbook import effects
from promptbook.cli_register import child_leaves, stateful_leaves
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


_CHECK: tuple[ArgSpec, ...] = (
    ("checker", "text", None),
    ("result", "choice", effects.CHECK_RESULTS),
    ("exclusion_metres", "int", None),
    NOTES,
)

CHECK_LEAVES: tuple[Leaf, ...] = child_leaves(
    entity="effect check",
    specs=_CHECK,
    creator=effects.schedule_check,
    lister=effects.list_checks,
    getter=effects.get_check,
    updater=effects.update_check,
    statuses=effects.CHECK_STATUSES,
    setter=effects.set_check_status,
    list_fields=("id", "checked_on", "checker", "result", "status"),
    add_specs=(("checked_on", "text", None),),
    add_required=("checker", "checked_on"),
    extra=(
        plain_report_leaf(
            "by-result",
            "effect checks grouped by result",
            effects.checks_by_result,
            ("result", "checks", "effects", "widest_exclusion_metres"),
        ),
    ),
)
