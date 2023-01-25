"""Generic record family: create/get/page/update/active.

Domain modules declare ``_F = Family(table, Record, entity)``
and bind one-line wrappers, instead of repeating the same five
arguments in every function. Unique rules raise
``{entity}_exists``; missing rows raise ``{entity}_not_found``.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Generic, TypeVar

from promptbook.errors import conflict, not_found, validation
from promptbook.store import Conn, Stamp, audit_event, insert_row, mutation, update_row
from promptbook.tables import TABLES
from promptbook.validation import FieldSpec, clean_fields, require_present


@dataclass(frozen=True)
class TimestampedRecord:
    id: int
    created_at: str
    updated_at: str


T = TypeVar("T", bound=TimestampedRecord)


@dataclass(frozen=True)
class Page(Generic[T]):
    items: list[T]
    total: int
    limit: int
    offset: int


def _row_to(cls: type[T], row: Any) -> T:
    return cls(**dict(row))


def get_record(
    conn: Conn, table: str, cls: type[T], entity: str, value: Any, *, column: str = "id"
) -> T:
    if column not in TABLES[table]:
        raise validation("unknown_column", f"unknown column {column}")
    row = conn.execute(f"SELECT * FROM {table} WHERE {column} = ?", (value,)).fetchone()
    if row is None:
        raise not_found(entity, value)
    return _row_to(cls, row)


def _check_unique(
    conn: Conn,
    table: str,
    entity: str,
    row: dict[str, Any],
    unique_field: str | None,
    unique_scope: dict[str, Any] | None,
    exclude_id: int | None = None,
) -> None:
    if unique_field is None:
        return
    clauses = [f"{unique_field} = ?"]
    params: list[Any] = [row.get(unique_field)]
    for field, value in (unique_scope or {}).items():
        clauses.append(f"{field} = ?")
        params.append(value)
    if exclude_id is not None:
        clauses.append("id != ?")
        params.append(exclude_id)
    found = conn.execute(
        f"SELECT id FROM {table} WHERE {' AND '.join(clauses)}", tuple(params)
    ).fetchone()
    if found is not None:
        raise conflict(f"{entity}_exists", f"{entity} {row.get(unique_field)} exists")


def create_record(
    conn: Conn,
    table: str,
    cls: type[T],
    entity: str,
    row: dict[str, Any],
    *,
    actor: str,
    now: Stamp = None,
    unique_field: str | None = None,
    unique_scope: dict[str, Any] | None = None,
) -> T:
    with mutation(conn, actor, now) as (_actor, stamp):
        _check_unique(conn, table, entity, row, unique_field, unique_scope)
        values = {**row, "created_at": stamp, "updated_at": stamp}
        record_id = insert_row(conn, table, values)
        audit_event(conn, _actor, stamp, f"{entity}.created", entity, record_id, "")
    return get_record(conn, table, cls, entity, record_id)


def filtered_page(
    conn: Conn,
    table: str,
    cls: type[T],
    *,
    order_by: str = "id",
    limit: int = 50,
    offset: int = 0,
    **filters: Any,
) -> Page[T]:
    if order_by not in TABLES[table]:
        raise validation("unknown_column", f"unknown column {order_by}")
    if limit < 1 or limit > 500 or offset < 0:
        raise validation("paging_invalid", "limit must be 1..500, offset >= 0")
    clauses: list[str] = []
    params: list[Any] = []
    for field, value in (filters.get("equals") or {}).items():
        if value is not None:
            clauses.append(f"{field} = ?")
            params.append(value)
    for field, value in (filters.get("flags") or {}).items():
        if value is not None:
            clauses.append(f"{field} = ?")
            params.append(int(value))
    for field, (value, allowed) in (filters.get("choices") or {}).items():
        if value is not None:
            if value not in allowed:
                raise validation(f"{field}_invalid", f"{field} must be one of {allowed}")
            clauses.append(f"{field} = ?")
            params.append(value)
    where = f" WHERE {' AND '.join(clauses)}" if clauses else ""
    total = conn.execute(f"SELECT COUNT(*) FROM {table}{where}", tuple(params)).fetchone()[0]
    rows = conn.execute(
        f"SELECT * FROM {table}{where} ORDER BY {order_by}, id LIMIT ? OFFSET ?",
        (*params, limit, offset),
    ).fetchall()
    return Page([_row_to(cls, row) for row in rows], int(total), limit, offset)


def update_record(
    conn: Conn,
    table: str,
    cls: type[T],
    entity: str,
    record_id: int,
    cleaned: dict[str, Any],
    *,
    actor: str,
    now: Stamp = None,
    unique_field: str | None = None,
    unique_scope: Any = None,
) -> T:
    current = get_record(conn, table, cls, entity, record_id)
    if not cleaned:
        return current
    scope = unique_scope(current) if callable(unique_scope) else unique_scope
    merged = {**vars(current), **cleaned}
    with mutation(conn, actor, now) as (_actor, stamp):
        _check_unique(conn, table, entity, merged, unique_field, scope, exclude_id=record_id)
        update_row(conn, table, record_id, {**cleaned, "updated_at": stamp})
        audit_event(conn, _actor, stamp, f"{entity}.updated", entity, record_id, "")
    return get_record(conn, table, cls, entity, record_id)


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
