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
