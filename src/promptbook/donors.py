"""Donors and donations."""

from __future__ import annotations

from dataclasses import dataclass

from promptbook.family import Family, TimestampedRecord
from promptbook.store import Conn, query_dicts
from promptbook.validation import FieldSpec

KINDS = ("individual", "company", "foundation", "anonymous")


@dataclass(frozen=True)
class Donor(TimestampedRecord):
    name: str
    email: str
    kind: str
    notes: str
    active: int


_DONORS = Family("donors", Donor, "donor")
_SPECS: dict[str, FieldSpec] = {
    "name": ("text", 160),
    "email": ("optional_text", 160),
    "kind": ("choice", KINDS),
    "notes": ("optional_text", 500),
}

create_donor = _DONORS.creator(_SPECS, "name", defaults={"kind": "individual"})
get_donor = _DONORS.get
list_donors = _DONORS.lister("name", "kind", KINDS)
update_donor = _DONORS.updater(_SPECS)
set_donor_active = _DONORS.active


def donor_totals(conn: Conn) -> list[dict[str, object]]:
    """Received donation totals per donor, largest first."""
    rows = query_dicts(
        conn,
        """
        SELECT d.id AS donor_id, d.name AS donor_name,
               COUNT(g.id) AS donations,
               COALESCE(SUM(g.amount_cents), 0) AS total_cents
        FROM donors d
        LEFT JOIN donations g
          ON g.donor_id = d.id AND g.status = 'received'
        GROUP BY d.id, d.name
        ORDER BY total_cents DESC, d.name
        """,
    )
    return [dict(row) for row in rows]
