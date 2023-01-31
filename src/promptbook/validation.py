"""Field validation shared by every record family.

A spec maps a field name to ``(kind, rule)``. Kinds: ``code``
(upper-case identifier), ``text``, ``optional_text``, ``choice``,
``int`` with ``(minimum, maximum, required)``, ``flag``, and
``money_cents``. Unknown fields and invalid values are refused;
nothing is clamped or defaulted silently.
"""

from __future__ import annotations

import re
from decimal import Decimal, InvalidOperation
from typing import Any

from promptbook.errors import validation

FieldSpec = tuple[str, Any]
_CODE = re.compile(r"^[A-Z0-9][A-Z0-9_-]*$")


def _clean_code(field: str, value: Any, maximum: int) -> str:
    if not isinstance(value, str) or not value.strip():
        raise validation(f"{field}_invalid", f"{field} must be a code")
    cleaned = value.strip().upper()
    if len(cleaned) > maximum or not _CODE.match(cleaned):
        raise validation(f"{field}_invalid", f"{field} must be a code")
    return cleaned


def _clean_text(field: str, value: Any, maximum: int, optional: bool) -> str:
    if value is None:
        if optional:
            return ""
        raise validation(f"{field}_required", f"{field} is required")
    if not isinstance(value, str):
        raise validation(f"{field}_invalid", f"{field} must be text")
    cleaned = value.strip()
    if not cleaned and not optional:
        raise validation(f"{field}_required", f"{field} is required")
    if len(cleaned) > maximum:
        raise validation(f"{field}_too_long", f"{field} exceeds {maximum} characters")
    return cleaned


def _clean_int(field: str, value: Any, rule: tuple[int, int, bool]) -> int | None:
    minimum, maximum, required = rule
    if value is None:
        if required:
            raise validation(f"{field}_required", f"{field} is required")
        return None
    if isinstance(value, bool) or not isinstance(value, int):
        raise validation(f"{field}_invalid", f"{field} must be an integer")
    if value < minimum or value > maximum:
        raise validation(
            f"{field}_out_of_range", f"{field} must be between {minimum} and {maximum}"
        )
    return value


def _clean_money(field: str, value: Any, rule: tuple[int, int, bool]) -> int | None:
    """USD cents as an exact integer; fractional cents refused.

    Strings are parsed through Decimal so ``"12.50"`` becomes
    1250 while ``"12.505"`` is refused rather than rounded.
    """
    minimum, maximum, required = rule
    if value is None:
        if required:
            raise validation(f"{field}_required", f"{field} is required")
        return None
    if isinstance(value, bool):
        raise validation(f"{field}_invalid", f"{field} must be USD cents")
    if isinstance(value, int):
        cents = value
    elif isinstance(value, str):
        try:
            amount = Decimal(value.strip())
        except InvalidOperation:
            raise validation(
                f"{field}_invalid", f"{field} must be USD cents"
            ) from None
        scaled = amount * 100
        if scaled != scaled.to_integral_value():
            raise validation(
                f"{field}_fractional_cents",
                f"{field} must not carry fractional cents",
            )
        cents = int(scaled)
    else:
        raise validation(f"{field}_invalid", f"{field} must be USD cents")
    if cents < minimum or cents > maximum:
        raise validation(
            f"{field}_out_of_range",
            f"{field} must be between {minimum} and {maximum} cents",
        )
    return cents


def clean_value(field: str, value: Any, spec: FieldSpec) -> Any:
    kind, rule = spec
    if kind == "code":
        return _clean_code(field, value, int(rule))
    if kind == "text":
        return _clean_text(field, value, int(rule), optional=False)
    if kind == "optional_text":
        return _clean_text(field, value, int(rule), optional=True)
    if kind == "choice":
        if value is None:
            return None
        if value not in rule:
            raise validation(f"{field}_invalid", f"{field} must be one of {rule}")
        return value
    if kind == "int":
        return _clean_int(field, value, rule)
    if kind == "money_cents":
        return _clean_money(field, value, rule)
    if kind == "flag":
        if value is None:
            return None
        if isinstance(value, bool):
            return int(value)
        if value in (0, 1):
            return int(value)
        raise validation(f"{field}_invalid", f"{field} must be yes or no")
    raise validation("field_spec_invalid", f"unknown spec kind {kind} for {field}")


def clean_fields(
    values: dict[str, Any], specs: dict[str, FieldSpec], *, partial: bool
) -> dict[str, Any]:
    """Validate ``values`` against ``specs``.

    With ``partial=False`` every spec field is materialised
    (missing optional text becomes ``""``, missing choices and
    optional ints become ``None``); required-ness of named
    fields is enforced by the caller via ``require_present``.
    With ``partial=True`` only supplied fields are returned.
    """
    unknown = sorted(set(values) - set(specs))
    if unknown:
        raise validation("unknown_field", f"unknown fields: {', '.join(unknown)}")
    cleaned: dict[str, Any] = {}
    for field, spec in specs.items():
        if field not in values:
            if partial:
                continue
            kind = spec[0]
            if kind == "optional_text":
                cleaned[field] = ""
            elif kind in ("choice", "flag") or (
                kind in ("int", "money_cents") and not spec[1][2]
            ):
                cleaned[field] = None
            continue
        cleaned[field] = clean_value(field, values[field], spec)
    return cleaned


def require_present(cleaned: dict[str, Any], entity: str, *fields: str) -> None:
    for field in fields:
        value = cleaned.get(field)
        if value is None or value == "":
            raise validation(f"{entity}_{field}_required", f"{field} is required")


def require_stale_days(stale_days: int, minimum: int, maximum: int) -> int:
    if isinstance(stale_days, bool) or not isinstance(stale_days, int):
        raise validation("stale_days_invalid", "stale_days must be an integer")
    if stale_days < minimum or stale_days > maximum:
        raise validation(
            "stale_days_invalid", f"stale_days must be between {minimum} and {maximum}"
        )
    return stale_days
