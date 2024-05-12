"""Payroll runs and payslip lines.

A run covers one pay period. Lines carry gross pay and
deductions in cents; net is always derived, never entered.
A run with no lines cannot be approved, and lines cannot
change once the run is approved.
"""

from __future__ import annotations

from dataclasses import dataclass

from promptbook.family import Family, TimestampedRecord
from promptbook.validation import FieldSpec

RUN_STATUSES = ("draft", "calculated", "approved", "paid", "cancelled")
RUN_TRANSITIONS = {
    "draft": ("calculated", "cancelled"),
    "calculated": ("approved", "draft", "cancelled"),
    "approved": ("paid",),
    "paid": (),
    "cancelled": ("draft",),
}
_PAY_MONEY = ("money_cents", (0, 2_000_000_000, False))


@dataclass(frozen=True)
class PayrollRun(TimestampedRecord):
    code: str
    period_start: str
    period_end: str
    status: str
    notes: str


_RUNS = Family("payroll_runs", PayrollRun, "payroll_run")
_RUN_SPECS: dict[str, FieldSpec] = {
    "code": ("code", 32),
    "notes": ("optional_text", 500),
}
get_run = _RUNS.get
update_run = _RUNS.updater(_RUN_SPECS, unique_field="code")
list_runs = _RUNS.lister("period_start", {"status": RUN_STATUSES}, active=False)
