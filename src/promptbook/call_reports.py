"""Rehearsal call reports: sheets and person histories.

Split from ``rehearsal_calls`` so call creation guards
and the printed-sheet queries stay separately readable.
"""

from __future__ import annotations

from typing import Any

from promptbook.people import get_person
from promptbook.rehearsals import get_rehearsal
from promptbook.store import Conn, query_dicts


def call_sheet(conn: Conn, rehearsal_id: int) -> list[dict[str, Any]]:
    """Everyone called to one rehearsal, in call-time order."""
    get_rehearsal(conn, rehearsal_id)
    return query_dicts(
        conn,
        """
        SELECT c.id AS call_id, p.code AS person_code, p.name AS person_name,
               r.name AS role_name, c.call_time, c.status, c.arrived_at,
               c.absence_reason
        FROM rehearsal_calls c
        JOIN people p ON p.id = c.person_id
        LEFT JOIN roles r ON r.id = c.role_id
        WHERE c.rehearsal_id = ?
        ORDER BY c.call_time, p.name
        """,
        (rehearsal_id,),
    )


def person_calls(conn: Conn, person_id: int) -> list[dict[str, Any]]:
    """A person's rehearsal calls across productions, by date."""
    get_person(conn, person_id)
    return query_dicts(
        conn,
        """
        SELECT c.id AS call_id, pr.code AS production_code,
               rh.rehearsal_on, rh.starts_at, rh.ends_at, rh.venue,
               c.call_time, c.status
        FROM rehearsal_calls c
        JOIN rehearsals rh ON rh.id = c.rehearsal_id
        JOIN productions pr ON pr.id = rh.production_id
        WHERE c.person_id = ?
        ORDER BY rh.rehearsal_on, rh.starts_at
        """,
        (person_id,),
    )
