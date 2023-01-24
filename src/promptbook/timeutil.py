"""Date and time parsing with typed refusals."""

from __future__ import annotations

from datetime import date, datetime, timezone

from promptbook.errors import validation


def parse_date(field: str, value: str) -> date:
    if not isinstance(value, str):
        raise validation(f"{field}_invalid", f"{field} must be YYYY-MM-DD")
    try:
        return date.fromisoformat(value.strip())
    except ValueError:
        raise validation(f"{field}_invalid", f"{field} must be YYYY-MM-DD") from None


def parse_window(since: str, until: str) -> tuple[date, date]:
    start = parse_date("since", since)
    end = parse_date("until", until)
    if end < start:
        raise validation("window_inverted", "until must not precede since")
    return start, end


def parse_time(field: str, value: str) -> str:
    """Validate an HH:MM wall-clock time, returned normalised."""
    if not isinstance(value, str):
        raise validation(f"{field}_invalid", f"{field} must be HH:MM")
    parts = value.strip().split(":")
    if len(parts) != 2:
        raise validation(f"{field}_invalid", f"{field} must be HH:MM")
    try:
        hour, minute = int(parts[0]), int(parts[1])
    except ValueError:
        raise validation(f"{field}_invalid", f"{field} must be HH:MM") from None
    if not (0 <= hour <= 23 and 0 <= minute <= 59):
        raise validation(f"{field}_invalid", f"{field} must be HH:MM")
    return f"{hour:02d}:{minute:02d}"


def now_stamp() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")
