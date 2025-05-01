"""Production archive boxes and research loans.

A box is packed, sealed, and loaned to researchers.
Sealing requires a counted contents list, and a box
with an open loan cannot be disposed of, so material
is never written off while it is out of the building.
"""

from __future__ import annotations

from dataclasses import dataclass

from promptbook.family import Family, TimestampedRecord
from promptbook.validation import FieldSpec

BOX_STATUSES = ("open", "sealed", "disposed")
BOX_TRANSITIONS = {
    "open": ("sealed", "disposed"),
    "sealed": ("open", "disposed"),
    "disposed": (),
}


@dataclass(frozen=True)
class ArchiveBox(TimestampedRecord):
    code: str
    production_id: int | None
    label: str
    location: str
    item_count: int
    sealed_on: str | None
    status: str
    notes: str

    @property
    def sealed(self) -> bool:
        return self.status == "sealed"


_BOXES = Family("archive_boxes", ArchiveBox, "archive_box")
_BOX_SPECS: dict[str, FieldSpec] = {
    "code": ("code", 32),
    "label": ("text", 240),
    "location": ("optional_text", 160),
    "item_count": ("int", (0, 100000, False)),
    "notes": ("optional_text", 500),
}
