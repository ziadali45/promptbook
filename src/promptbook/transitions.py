"""Generic status-transition seam for stateful families.

Productions, castings, bookings, performances, and ticket
sales all move through a declared status graph. The graph
stays with each family; validating a move and applying it
with an audit event lives here once, instead of being
rewritten per family.
"""

from __future__ import annotations

from collections.abc import Callable, Mapping
from typing import Any

from promptbook.errors import conflict
from promptbook.store import Conn, Stamp, audit_event, mutation, update_row

TransitionMap = Mapping[str, tuple[str, ...]]


def check_transition(
    entity: str,
    current: str,
    target: str,
    statuses: tuple[str, ...],
    transitions: TransitionMap,
) -> None:
    if target not in statuses:
        raise conflict(f"{entity}_status_invalid", f"unknown {entity} status {target}")
    if target not in transitions.get(current, ()):
        raise conflict(
            f"{entity}_transition_invalid",
            f"{entity} cannot move {current} to {target}",
        )


def apply_status(
    conn: Conn,
    table: str,
    entity: str,
    record_id: int,
    target: str,
    *,
    actor: str,
    now: Stamp = None,
    extra_fields: dict[str, object] | None = None,
) -> None:
    with mutation(conn, actor, now) as (_actor, stamp):
        fields: dict[str, object] = {"status": target, "updated_at": stamp}
        fields.update(extra_fields or {})
        update_row(conn, table, record_id, fields)
        audit_event(conn, _actor, stamp, f"{entity}.status", entity, record_id, target)


def status_setter(
    table: str,
    entity: str,
    getter: Callable[..., Any],
    statuses: tuple[str, ...],
    transitions: TransitionMap,
    *,
    guard: Callable[[Conn, Any, str, dict[str, Any]], None] | None = None,
) -> Callable[..., Any]:
    """The set-status function stateful families repeat.

    The whole move runs inside one write transaction so a
    guard that reads current state (acceptance conflicts,
    venue windows) cannot race another writer. A guard may
    add fields to the update through the ``extra`` dict it
    receives, which is how a return date rides along with a
    status change instead of becoming a second write.
    """

    def set_status(
        conn: Conn,
        record_id: int,
        *,
        actor: str,
        status: str,
        now: Stamp = None,
        **extra: Any,
    ) -> Any:
        with mutation(conn, actor, now):
            record = getter(conn, record_id)
            check_transition(entity, record.status, status, statuses, transitions)
            if guard is not None:
                guard(conn, record, status, extra)
            apply_status(
                conn,
                table,
                entity,
                record_id,
                status,
                actor=actor,
                now=now,
                extra_fields=extra or None,
            )
        return getter(conn, record_id)

    return set_status
