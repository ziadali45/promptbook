"""Generic status-transition seam for stateful families.

Productions, castings, bookings, performances, and ticket
sales all move through a declared status graph. The graph
stays with each family; validating a move and applying it
with an audit event lives here once, instead of being
rewritten per family.
"""

from __future__ import annotations

from collections.abc import Mapping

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
        raise conflict(
            f"{entity}_status_invalid", f"unknown {entity} status {target}"
        )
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
        audit_event(
            conn, _actor, stamp, f"{entity}.status", entity, record_id, target
        )
