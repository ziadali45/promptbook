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
from promptbook.store import Conn, Stamp, audit_event, mutation, query_dicts, update_row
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


def return_loan(
    conn: Conn,
    loan_id: int,
    *,
    actor: str,
    returned_on: str,
    now: Stamp = None,
) -> ArchiveLoan:
    """Return a loaned archive box, stamping the return date."""
    with mutation(conn, actor, now) as (_actor, stamp):
        loan = get_loan(conn, loan_id)
        if loan.status not in ("on_loan", "lost"):
            raise conflict("archive_loan_not_open", "only an open loan can return")
        if returned_on < loan.loaned_on:
            raise conflict("archive_return_before_loan", "return predates the loan")
        update_row(
            conn,
            "archive_loans",
            loan_id,
            {"status": "returned", "returned_on": returned_on, "updated_at": stamp},
        )
        audit_event(
            conn, _actor, stamp, "archive_loan.returned", "archive_loan", loan_id, returned_on
        )
    return get_loan(conn, loan_id)


def _loan_guard(conn: Conn, loan: ArchiveLoan, target: str, extra: dict[str, Any]) -> None:
    if target == "returned":
        raise conflict("archive_return_via_return", "return through return so dates stamp")


set_loan_status = status_setter(
    "archive_loans",
    "archive_loan",
    get_loan,
    LOAN_STATUSES,
    LOAN_TRANSITIONS,
    guard=_loan_guard,
)


def boxes_by_location(conn: Conn) -> list[dict[str, Any]]:
    """Archive boxes and item totals grouped by location."""
    return query_dicts(
        conn,
        """
        SELECT COALESCE(NULLIF(location, ''), 'unlocated') AS location,
               COUNT(*) AS boxes,
               SUM(status = 'sealed') AS sealed_boxes,
               SUM(item_count) AS items
        FROM archive_boxes
        WHERE status != 'disposed'
        GROUP BY location
        ORDER BY boxes DESC, location
        """,
    )


def loans_by_borrower(conn: Conn) -> list[dict[str, Any]]:
    """Archive loans and open loans grouped by borrower."""
    return query_dicts(
        conn,
        """
        SELECT borrower, COUNT(*) AS loans,
               SUM(status = 'on_loan') AS open_loans,
               SUM(status = 'lost') AS lost_loans,
               MIN(CASE WHEN status = 'on_loan'
                        THEN due_on END) AS earliest_due_on
        FROM archive_loans
        GROUP BY borrower
        ORDER BY open_loans DESC, borrower
        """,
    )
