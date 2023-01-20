"""Typed errors with stable machine-readable codes.

Every refusal Promptbook makes carries a stable ``code`` so the
CLI can map it to an exit status and scripts can branch on it
without parsing prose. Nothing is silently clamped, defaulted,
or skipped: invalid input is refused with one of these errors.
"""

from __future__ import annotations


class PromptbookError(Exception):
    """Base error: a stable code plus a human-readable message."""

    def __init__(self, code: str, message: str) -> None:
        super().__init__(message)
        self.code = code
        self.message = message


class ValidationError(PromptbookError):
    """Input that cannot be accepted as given (CLI exit 2)."""


class ConflictError(PromptbookError):
    """Input that conflicts with recorded state (CLI exit 1)."""


class NotFoundError(PromptbookError):
    """A referenced record does not exist (CLI exit 1)."""


def validation(code: str, message: str) -> ValidationError:
    return ValidationError(code, message)


def conflict(code: str, message: str) -> ConflictError:
    return ConflictError(code, message)


def not_found(entity: str, value: object) -> NotFoundError:
    return NotFoundError(f"{entity}_not_found",
                         f"{entity} {value} not found")
