"""Young performer licences and chaperone shifts."""

from __future__ import annotations

import sqlite3

from conftest import CliRunner, act, make_person, raises_code
from promptbook.young_performers import (
    YoungPerformerLicence,
    apply_licence,
    licence_hours,
    licences_expiring,
    list_shifts,
    roster_shift,
    set_licence_status,
    unchaperoned_shifts,
)


def _granted(conn: sqlite3.Connection, **overrides: object) -> YoungPerformerLicence:
    performer = make_person(conn, code="PER-YOUNG", name="Young Performer")
    values: dict[str, object] = {
        "code": "LIC-YOUNG",
        "person_id": performer.id,
        "guardian": "Pat Guardian",
        "issued_on": "2027-03-01",
        "expires_on": "2027-05-31",
        "max_hours_week": 6,
    }
    values.update(overrides)
    licence = act(apply_licence, conn, **values)
    return act(set_licence_status, conn, licence.id, status="granted")
