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
            return self.update(conn, record_id, cleaned, actor, now, **options)

        return update

    def creator(
        self,
        specs: dict[str, FieldSpec],
        *required: str,
        defaults: dict[str, Any] | None = None,
        active: bool = True,
        **options: Any,
    ) -> Any:
        """The create-register-record function families repeat."""

        def create(conn: Conn, *, actor: str, now: Stamp = None, **values: Any) -> T:
            cleaned = clean_fields(values, specs, partial=False)
            require_present(cleaned, self.entity, *required)
            for field, value in (defaults or {}).items():
                if cleaned.get(field) is None:
                    cleaned[field] = value
            row = {**cleaned, "active": 1} if active else cleaned
            return self.create(conn, row, actor, now, **options)

        return create

    def lister(
        self,
        order_by: str,
        choice_field: Any = None,
        choices: Any = None,
        *,
        active: bool = True,
        equals: tuple[str, ...] = (),
    ) -> Any:
        """The list-register function every family repeats."""
        if isinstance(choice_field, dict):
            choice_map = dict(choice_field)
        elif choice_field is not None:
            choice_map = {choice_field: choices}
        else:
            choice_map = {}
        has_active = active

        def list_records(
            conn: Conn,
            *,
            active: bool | None = None,
            limit: int = 50,
            offset: int = 0,
            **kwargs: Any,
        ) -> Page[T]:
            filters: dict[str, Any] = {}
            if has_active:
                filters["flags"] = {"active": active}
            if choice_map:
                filters["choices"] = {
                    field: (kwargs.pop(field, None), allowed)
                    for field, allowed in choice_map.items()
                }
            if equals:
