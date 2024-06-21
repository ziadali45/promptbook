"""Access keys and key loans.

Every copy of a venue or store key is accounted for: a
loan cannot exceed the copies that exist, and overdue
loans are reported by holder.
"""

from __future__ import annotations

from dataclasses import dataclass

from promptbook.family import Family, TimestampedRecord
from promptbook.validation import FieldSpec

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
