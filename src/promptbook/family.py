"""Record families: one table, type, and entity bound once.

Domain modules declare ``_F = Family(table, Record,
entity)`` and bind one-line wrappers instead of repeating
the same arguments in every function. The primitives live
in ``record``; this module is the ergonomic seam over
them, split out as the family surface grew.
"""

from __future__ import annotations

from typing import Any, Generic, TypeVar

from promptbook.record import (
    Page,
    TimestampedRecord,
    create_record,
    filtered_page,
    get_record,
    update_record,
)
from promptbook.store import Conn, Stamp, audit_event, mutation, update_row
from promptbook.validation import FieldSpec, clean_fields, require_present

T = TypeVar("T", bound=TimestampedRecord)

__all__ = ["Family", "Page", "TimestampedRecord"]
class Family(Generic[T]):
    """One record family's table, type, and entity, bound once."""

    def __init__(self, table: str, cls: type[T], entity: str) -> None:
        self.table, self.cls, self.entity = table, cls, entity

    def create(
        self, conn: Conn, row: dict[str, Any], actor: str, now: Stamp = None, **options: Any
    ) -> T:
        return create_record(
            conn, self.table, self.cls, self.entity, row, actor=actor, now=now, **options
        )

    def get(self, conn: Conn, value: Any, *, column: str = "id") -> T:
        return get_record(conn, self.table, self.cls, self.entity, value, column=column)

    def page(
        self, conn: Conn, order_by: str = "id", limit: int = 50, offset: int = 0, **filters: Any
    ) -> Page[T]:
        return filtered_page(
            conn, self.table, self.cls, order_by=order_by, limit=limit, offset=offset, **filters
        )

    def update(
        self,
        conn: Conn,
        record_id: int,
        cleaned: dict[str, Any],
        actor: str,
        now: Stamp = None,
        **options: Any,
    ) -> T:
        return update_record(
            conn,
            self.table,
            self.cls,
            self.entity,
            record_id,
            cleaned,
            actor=actor,
            now=now,
            **options,
        )

    def updater(
        self, specs: dict[str, FieldSpec], drop: tuple[str, ...] = (), **options: Any
    ) -> Any:
        """The partial-update function register families repeat."""

        def update(
            conn: Conn, record_id: int, *, actor: str, now: Stamp = None, **values: Any
        ) -> T:
            cleaned = clean_fields(values, specs, partial=True)
            for field in drop:
                cleaned.pop(field, None)
