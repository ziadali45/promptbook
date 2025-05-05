"""Production archive boxes and research loans.

A box is packed, sealed, and loaned to researchers.
Sealing requires a counted contents list, and a box
with an open loan cannot be disposed of, so material
is never written off while it is out of the building.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from promptbook.errors import conflict
from promptbook.family import Family, TimestampedRecord
from promptbook.productions import get_production
from promptbook.store import Conn, query_dicts
from promptbook.transitions import status_setter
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
get_box = _BOXES.get
update_box = _BOXES.updater(_BOX_SPECS, unique_field="code")
list_boxes = _BOXES.lister("code", {"status": BOX_STATUSES}, active=False)

pack_box = _BOXES.creator(
    _BOX_SPECS,
    "code",
    "label",
    defaults={"item_count": 0, "status": "open"},
    active=False,
    dates=("sealed_on",),
    refs=(("production_id", get_production),),
    unique_field="code",
)


def _box_guard(conn: Conn, box: ArchiveBox, target: str, extra: dict[str, Any]) -> None:
    if target == "sealed" and not box.item_count:
        raise conflict("archive_box_empty", "count the contents before sealing")
    if target == "disposed":
        open_loans = query_dicts(
            conn,
            """
            SELECT COUNT(*) AS open_loans FROM archive_loans
            WHERE box_id = ? AND status = 'on_loan'
            """,
            (box.id,),
        )
        if int(open_loans[0]["open_loans"]):
            raise conflict("archive_box_on_loan", "recall the loan before disposal")


set_box_status = status_setter(
    "archive_boxes",
    "archive_box",
    get_box,
    BOX_STATUSES,
    BOX_TRANSITIONS,
    guard=_box_guard,
)


LOAN_STATUSES = ("on_loan", "returned", "lost")
LOAN_TRANSITIONS = {
    "on_loan": ("returned", "lost"),
    "returned": (),
    "lost": ("returned",),
}


@dataclass(frozen=True)
class ArchiveLoan(TimestampedRecord):
    box_id: int
    borrower: str
    loaned_on: str
    due_on: str
    returned_on: str | None
    status: str
    notes: str

    @property
    def open_loan(self) -> bool:
        return self.status == "on_loan"


_LOANS = Family("archive_loans", ArchiveLoan, "archive_loan")
_LOAN_SPECS: dict[str, FieldSpec] = {
    "borrower": ("text", 200),
    "notes": ("optional_text", 500),
}
get_loan = _LOANS.get
update_loan = _LOANS.updater(_LOAN_SPECS)
list_loans = _LOANS.child_lister(get_box, "box_id", "due_on", LOAN_STATUSES)


def _loan_parent_guard(box: ArchiveBox) -> None:
    if box.status == "disposed":
        raise conflict("archive_box_disposed", "a disposed box cannot be loaned")


loan_box = _LOANS.child_creator(
    get_box,
    "box_id",
    _LOAN_SPECS,
    "borrower",
    defaults={"status": "on_loan"},
    dates=("loaned_on", "due_on"),
    required_dates=("loaned_on", "due_on"),
    window=("loaned_on", "due_on", "archive_loan_window_invalid", "due before loaned"),
    parent_guard=_loan_parent_guard,
)
