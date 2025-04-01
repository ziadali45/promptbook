"""Special effects and their safety checks.

An effect is planned, approved, and only fired through
the firing action, which requires a passed safety check
and an unexpired operator licence. Each firing moves
the count and the spent total together.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from promptbook.errors import conflict
from promptbook.family import Family, TimestampedRecord
from promptbook.productions import get_production
from promptbook.store import Conn, Stamp, audit_event, mutation, query_dicts, update_row
from promptbook.transitions import status_setter
from promptbook.validation import FieldSpec

EFFECT_KINDS = ("pyro", "smoke", "flame", "confetti", "water", "strobe")
EFFECT_STATUSES = ("planned", "approved", "suspended", "retired")
EFFECT_TRANSITIONS = {
    "planned": ("approved", "retired"),
    "approved": ("suspended", "retired"),
    "suspended": ("approved", "retired"),
    "retired": ("planned",),
}


@dataclass(frozen=True)
class SpecialEffect(TimestampedRecord):
    code: str
    name: str
    kind: str
    production_id: int | None
    operator_name: str
    licence_expires_on: str | None
    unit_cost_cents: int
    fired_count: int
    spent_cents: int
    status: str
    notes: str

    @property
    def average_cost_cents(self) -> int:
        if not self.fired_count:
            return 0
        return self.spent_cents // self.fired_count


_EFFECTS = Family("special_effects", SpecialEffect, "special_effect")
_EFFECT_SPECS: dict[str, FieldSpec] = {
    "code": ("code", 32),
    "name": ("text", 200),
    "kind": ("choice", EFFECT_KINDS),
    "operator_name": ("optional_text", 160),
    "unit_cost_cents": ("money_cents", (0, 10_000_000_000, False)),
    "notes": ("optional_text", 500),
}
get_effect = _EFFECTS.get
update_effect = _EFFECTS.updater(_EFFECT_SPECS, unique_field="code")
list_effects = _EFFECTS.lister("code", {"status": EFFECT_STATUSES}, active=False)

plan_effect = _EFFECTS.creator(
    _EFFECT_SPECS,
    "code",
    "name",
    defaults={
        "kind": "pyro",
        "unit_cost_cents": 0,
        "fired_count": 0,
        "spent_cents": 0,
        "status": "planned",
    },
    active=False,
    dates=("licence_expires_on",),
    refs=(("production_id", get_production),),
    unique_field="code",
)


def _effect_guard(conn: Conn, effect: SpecialEffect, target: str, extra: dict[str, Any]) -> None:
    if target == "approved" and not effect.operator_name:
        raise conflict("effect_operator_required", "name the licensed operator first")
    if target == "retired":
        pending = query_dicts(
            conn,
            """
            SELECT COUNT(*) AS pending_checks FROM effect_checks
            WHERE effect_id = ? AND status = 'scheduled'
            """,
            (effect.id,),
        )
        if int(pending[0]["pending_checks"]):
            raise conflict("effect_checks_pending", "settle scheduled checks first")


set_effect_status = status_setter(
    "special_effects",
    "special_effect",
    get_effect,
    EFFECT_STATUSES,
    EFFECT_TRANSITIONS,
    guard=_effect_guard,
)


CHECK_RESULTS = ("pending", "passed", "failed")
CHECK_STATUSES = ("scheduled", "completed", "cancelled")
CHECK_TRANSITIONS = {
    "scheduled": ("completed", "cancelled"),
    "completed": (),
    "cancelled": ("scheduled",),
}


@dataclass(frozen=True)
class EffectCheck(TimestampedRecord):
    effect_id: int
    checked_on: str
    checker: str
    result: str
    exclusion_metres: int
    status: str
    notes: str

    @property
    def passed(self) -> bool:
        return self.status == "completed" and self.result == "passed"


_CHECKS = Family("effect_checks", EffectCheck, "effect_check")
_CHECK_SPECS: dict[str, FieldSpec] = {
    "checker": ("text", 160),
    "result": ("choice", CHECK_RESULTS),
    "exclusion_metres": ("int", (0, 500, False)),
    "notes": ("optional_text", 500),
}
get_check = _CHECKS.get
update_check = _CHECKS.updater(_CHECK_SPECS)
list_checks = _CHECKS.child_lister(get_effect, "effect_id", "checked_on", CHECK_STATUSES)


def _check_parent_guard(effect: SpecialEffect) -> None:
    if effect.status == "retired":
        raise conflict("effect_retired", "a retired effect takes no checks")


schedule_check = _CHECKS.child_creator(
    get_effect,
    "effect_id",
    _CHECK_SPECS,
    "checker",
    defaults={"result": "pending", "exclusion_metres": 0, "status": "scheduled"},
    dates=("checked_on",),
    required_dates=("checked_on",),
    parent_guard=_check_parent_guard,
)


def _check_guard(conn: Conn, check: EffectCheck, target: str, extra: dict[str, Any]) -> None:
    if target == "completed" and check.result == "pending":
        raise conflict("effect_check_result_required", "record pass or fail first")


set_check_status = status_setter(
    "effect_checks",
    "effect_check",
    get_check,
    CHECK_STATUSES,
    CHECK_TRANSITIONS,
    guard=_check_guard,
)


def fire_effect(
    conn: Conn,
    effect_id: int,
    *,
    actor: str,
    fired_on: str,
    now: Stamp = None,
) -> SpecialEffect:
    """Fire an approved effect after a passed safety check."""
    with mutation(conn, actor, now) as (_actor, stamp):
        approved_effect = get_effect(conn, effect_id)
        if approved_effect.status != "approved":
            raise conflict("effect_not_approved", "only an approved effect can fire")
        if (
            approved_effect.licence_expires_on is not None
            and approved_effect.licence_expires_on < fired_on
        ):
            raise conflict("effect_licence_expired", "operator licence has expired")
        passed_checks = query_dicts(
            conn,
            """
            SELECT COUNT(*) AS passed_checks FROM effect_checks
            WHERE effect_id = ? AND status = 'completed'
              AND result = 'passed' AND checked_on <= ?
            """,
            (effect_id, fired_on),
        )
        if not int(passed_checks[0]["passed_checks"]):
            raise conflict("effect_check_required", "a passed check must come first")
        update_row(
            conn,
            "special_effects",
            effect_id,
            {
                "fired_count": approved_effect.fired_count + 1,
                "spent_cents": approved_effect.spent_cents + approved_effect.unit_cost_cents,
                "updated_at": stamp,
            },
        )
        audit_event(
            conn, _actor, stamp, "special_effect.fired", "special_effect", effect_id, fired_on
        )
    return get_effect(conn, effect_id)


def effects_by_kind(conn: Conn) -> list[dict[str, Any]]:
    """Effect counts, firings, and spend grouped by kind."""
    return query_dicts(
        conn,
        """
        SELECT kind, COUNT(*) AS effects,
               SUM(status = 'approved') AS approved,
               SUM(fired_count) AS firings,
               SUM(spent_cents) AS spent_cents
        FROM special_effects
        WHERE status != 'retired'
        GROUP BY kind
        ORDER BY spent_cents DESC, kind
        """,
    )


def checks_by_result(conn: Conn) -> list[dict[str, Any]]:
    """Completed safety checks grouped by result."""
    return query_dicts(
        conn,
        """
        SELECT result, COUNT(*) AS checks,
               COUNT(DISTINCT effect_id) AS effects,
               MAX(exclusion_metres) AS widest_exclusion_metres,
               MAX(checked_on) AS latest_check_on
        FROM effect_checks
        WHERE status = 'completed'
        GROUP BY result
        ORDER BY checks DESC, result
        """,
    )
