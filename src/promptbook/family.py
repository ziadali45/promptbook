"""Record families: one table, type, and entity bound once.

Domain modules declare ``_F = Family(table, Record,
entity)`` and bind one-line wrappers instead of repeating
the same arguments in every function. The primitives live
in ``record``; this module is the ergonomic seam over
them, split out as the family surface grew.
"""

from __future__ import annotations

from collections.abc import Callable
from typing import Any, Generic, TypeVar

from promptbook.errors import conflict
from promptbook.record import (
    Page,
    TimestampedRecord,
    create_record,
    filtered_page,
    get_record,
    update_record,
)
from promptbook.store import Conn, Stamp, audit_event, mutation, update_row
from promptbook.timeutil import parse_date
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

    def _prepare_row(
        self,
        conn: Conn,
        specs: dict[str, FieldSpec],
        required: tuple[str, ...],
        values: dict[str, Any],
        *,
        defaults: dict[str, Any] | None = None,
        dates: tuple[str, ...] = (),
        required_dates: tuple[str, ...] = (),
        refs: tuple[tuple[str, Any], ...] = (),
        required_refs: tuple[str, ...] = (),
        window: tuple[str, str, str, str] | None = None,
        row_guard: Any = None,
    ) -> dict[str, Any]:
        """Clean spec fields, parse dates, and check references.

        Shared by register and child creators so a family
        declares its dates, references, defaults, and date
        window once instead of re-parsing them per creator.
        """
        references: dict[str, Any] = {}
        for field, getter in refs:
            value = values.pop(field, None)
            if value is not None:
                getter(conn, value)
            references[field] = value
        parsed: dict[str, Any] = {}
        for field in dates:
            raw_day = values.pop(field, None)
            parsed[field] = parse_date(field, raw_day).isoformat() if raw_day else None
        cleaned = clean_fields(values, specs, partial=False)
        require_present(cleaned, self.entity, *required)
        require_present(parsed, self.entity, *required_dates)
        require_present(references, self.entity, *required_refs)
        if window is not None:
            start_field, end_field, code, message = window
            start_day, end_day = parsed.get(start_field), parsed.get(end_field)
            if start_day is not None and end_day is not None and end_day < start_day:
                raise conflict(code, message)
        for field, value in (defaults or {}).items():
            if cleaned.get(field) is None:
                cleaned[field] = value
        prepared_row = {**cleaned, **references, **parsed}
        if row_guard is not None:
            row_guard(prepared_row)
        return prepared_row

    def creator(
        self,
        specs: dict[str, FieldSpec],
        *required: str,
        defaults: dict[str, Any] | None = None,
        active: bool = True,
        dates: tuple[str, ...] = (),
        required_dates: tuple[str, ...] = (),
        refs: tuple[tuple[str, Any], ...] = (),
        required_refs: tuple[str, ...] = (),
        window: tuple[str, str, str, str] | None = None,
        row_guard: Any = None,
        **options: Any,
    ) -> Callable[..., T]:
        """The create-register-record function families repeat."""

        def create(conn: Conn, *, actor: str, now: Stamp = None, **values: Any) -> T:
            row = self._prepare_row(
                conn,
                specs,
                required,
                values,
                defaults=defaults,
                dates=dates,
                required_dates=required_dates,
                refs=refs,
                required_refs=required_refs,
                window=window,
                row_guard=row_guard,
            )
            if active:
                row = {**row, "active": 1}
            return self.create(conn, row, actor, now, **options)

        return create

    def child_creator(
        self,
        parent_get: Any,
        foreign_key: str,
        specs: dict[str, FieldSpec],
        *required: str,
        defaults: dict[str, Any] | None = None,
        extra: dict[str, Any] | None = None,
        dates: tuple[str, ...] = (),
        required_dates: tuple[str, ...] = (),
        refs: tuple[tuple[str, Any], ...] = (),
        required_refs: tuple[str, ...] = (),
        window: tuple[str, str, str, str] | None = None,
        parent_guard: Any = None,
        row_guard: Any = None,
        unique_scope_fields: tuple[str, ...] = (),
        **options: Any,
    ) -> Any:
        """The create-child-of-a-parent function families repeat.

        Date fields arrive as keyword values beside the spec
        fields and are parsed here, so a family declares its
        dates once instead of re-parsing them per creator.
        """

        def create(
            conn: Conn,
            parent_id: int | None = None,
            *,
            actor: str,
            now: Stamp = None,
            **values: Any,
        ) -> T:
            if parent_id is None:
                parent_id = values.pop(foreign_key, None)
            if parent_id is None:
                raise conflict(
                    f"{self.entity}_{foreign_key}_required",
                    f"{foreign_key} is required",
                )
            parent = parent_get(conn, parent_id)
            if parent_guard is not None:
                parent_guard(parent)
            prepared = self._prepare_row(
                conn,
                specs,
                required,
                values,
                defaults=defaults,
                dates=dates,
                required_dates=required_dates,
                refs=refs,
                required_refs=required_refs,
                window=window,
                row_guard=row_guard,
            )
            row = {**prepared, foreign_key: parent_id, **(extra or {})}
            create_options = dict(options)
            if unique_scope_fields:
                create_options["unique_scope"] = {
                    field: row[field] for field in unique_scope_fields
                }
            return self.create(conn, row, actor, now, **create_options)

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
                filters["equals"] = {field: kwargs.pop(field, None) for field in equals}
            if kwargs:
                raise TypeError(f"unexpected filters: {sorted(kwargs)}")
            return self.page(conn, order_by, limit, offset, **filters)

        return list_records

    def child_lister(
        self, parent_get: Any, foreign_key: str, order_by: str, status_choices: Any = None
    ) -> Any:
        """List children of a parent record."""

        def list_children(
            conn: Conn,
            parent_id: int,
            *,
            status: str | None = None,
            limit: int = 100,
            offset: int = 0,
        ) -> Page[T]:
            parent_get(conn, parent_id)
            if status_choices is None:
                if status is not None:
                    raise TypeError("status filter not supported")
                return self.page(conn, order_by, limit, offset, equals={foreign_key: parent_id})
            return self.page(
                conn,
                order_by,
                limit,
                offset,
                equals={foreign_key: parent_id},
                choices={"status": (status, status_choices)},
            )

        return list_children

    def active(
        self,
        conn: Conn,
        record_id: int,
        actor: str,
        active: bool,
        now: Stamp = None,
        **options: Any,
    ) -> T:
        current = self.get(conn, record_id)
        if bool(vars(current)["active"]) == active:
            return current
        with mutation(conn, actor, now) as (_actor, stamp):
            update_row(conn, self.table, record_id, {"active": int(active), "updated_at": stamp})
            audit_event(
                conn,
                _actor,
                stamp,
                f"{self.entity}.active",
                self.entity,
                record_id,
                "active" if active else "inactive",
            )
        return self.get(conn, record_id)
