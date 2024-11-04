"""Access keys and key loans.

Every copy of a venue or store key is accounted for: a
loan cannot exceed the copies that exist, and overdue
loans are reported by holder.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from promptbook.errors import conflict
from promptbook.family import Family, TimestampedRecord
from promptbook.people import get_person
from promptbook.store import Conn, Stamp, mutation, query_dicts
from promptbook.timeutil import as_of_day, parse_date
from promptbook.transitions import status_setter
from promptbook.validation import FieldSpec, clean_fields, require_present

LOAN_STATUSES = ("out", "returned", "lost")
LOAN_TRANSITIONS = {
    "out": ("returned", "lost"),
    "returned": (),
    "lost": ("returned",),
}


@dataclass(frozen=True)
class AccessKey(TimestampedRecord):
    code: str
    label: str
    venue: str
    copies: int
    notes: str
    active: int


_KEYS = Family("access_keys", AccessKey, "access_key")
_KEY_SPECS: dict[str, FieldSpec] = {
    "code": ("code", 32),
    "label": ("text", 160),
    "venue": ("optional_text", 160),
    "copies": ("int", (1, 100, False)),
    "notes": ("optional_text", 500),
}
create_key = _KEYS.creator(_KEY_SPECS, "code", "label", defaults={"copies": 1}, unique_field="code")
get_key = _KEYS.get
list_keys = _KEYS.lister("code")
update_key = _KEYS.updater(_KEY_SPECS, unique_field="code")
set_key_active = _KEYS.active


@dataclass(frozen=True)
class KeyLoan(TimestampedRecord):
    key_id: int
    person_id: int | None
    holder: str
    issued_on: str
    due_on: str | None
    returned_on: str | None
    status: str
    notes: str


_LOANS = Family("key_loans", KeyLoan, "key_loan")
_LOAN_SPECS: dict[str, FieldSpec] = {
    "holder": ("text", 160),
    "notes": ("optional_text", 500),
}
get_loan = _LOANS.get
update_loan = _LOANS.updater(_LOAN_SPECS)
list_loans = _LOANS.child_lister(get_key, "key_id", "issued_on", LOAN_STATUSES)


def issue_key(
    conn: Conn,
    key_id: int,
    *,
    actor: str,
    issued_on: str,
    due_on: str | None = None,
    person_id: int | None = None,
    now: Stamp = None,
    **values: Any,
) -> KeyLoan:
    """Issue one copy; copies out cannot exceed copies held."""
    cleaned = clean_fields(values, _LOAN_SPECS, partial=False)
    require_present(cleaned, "key_loan", "holder")
    issued = parse_date("issued_on", issued_on)
    due = parse_date("due_on", due_on) if due_on else None
    if due is not None and due < issued:
        raise conflict("key_due_invalid", "due date cannot precede issue")
    if person_id is not None:
        get_person(conn, person_id)
    with mutation(conn, actor, now):
        key = get_key(conn, key_id)
        if not key.active:
            raise conflict("key_inactive", "inactive key cannot be issued")
        out = query_dicts(
            conn,
            "SELECT COUNT(*) AS out_count FROM key_loans WHERE key_id = ? AND status = 'out'",
            (key_id,),
        )[0]
        if int(out["out_count"]) >= key.copies:
            raise conflict("key_none_available", "every copy is already out")
        row = {
            **cleaned,
            "key_id": key_id,
            "person_id": person_id,
            "issued_on": issued.isoformat(),
            "due_on": due.isoformat() if due else None,
            "status": "out",
        }
        return _LOANS.create(conn, row, actor, now)


def _loan_guard(conn: Conn, loan: KeyLoan, target: str, extra: dict[str, Any]) -> None:
    if target == "returned" and not extra.get("returned_on"):
        raise conflict("key_return_date_required", "returning a key needs a date")


set_loan_status = status_setter(
    "key_loans", "key_loan", get_loan, LOAN_STATUSES, LOAN_TRANSITIONS, guard=_loan_guard
)


def overdue_loans(conn: Conn, *, as_of: str) -> list[dict[str, Any]]:
    """Keys still out past their due date."""
    loan_day = as_of_day(as_of)
    return query_dicts(
        conn,
        """
        SELECT l.id AS loan_id, k.code AS key_code, k.label,
               l.holder, l.issued_on, l.due_on,
               CAST(julianday(?) - julianday(l.due_on) AS INTEGER)
                   AS days_overdue
        FROM key_loans l
        JOIN access_keys k ON k.id = l.key_id
        WHERE l.status = 'out' AND l.due_on IS NOT NULL
          AND l.due_on < ?
        ORDER BY l.due_on, l.holder
        """,
        (loan_day, loan_day),
    )


def keys_out(conn: Conn) -> list[dict[str, Any]]:
    """Copies out against copies held, per key."""
    return query_dicts(
        conn,
        """
        SELECT k.id AS key_id, k.code, k.label, k.copies,
               COALESCE(SUM(l.status = 'out'), 0) AS copies_out,
               COALESCE(SUM(l.status = 'lost'), 0) AS copies_lost
        FROM access_keys k
        LEFT JOIN key_loans l ON l.key_id = k.id
        GROUP BY k.id, k.code, k.label, k.copies
        ORDER BY k.code
        """,
    )
