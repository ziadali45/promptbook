"""Payroll runs and payslip lines.

A run covers one pay period. Lines carry gross pay and
deductions in cents; net is always derived, never entered.
A run with no lines cannot be approved, and lines cannot
change once the run is approved.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from promptbook.contracts import get_contract
from promptbook.errors import conflict
from promptbook.family import Family, TimestampedRecord
from promptbook.people import get_person
from promptbook.store import Conn, Stamp, mutation, query_dicts
from promptbook.timeutil import parse_date
from promptbook.transitions import status_setter
from promptbook.validation import FieldSpec, clean_fields, require_present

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


def create_run(
    conn: Conn,
    *,
    actor: str,
    period_start: str,
    period_end: str,
    now: Stamp = None,
    **values: Any,
) -> PayrollRun:
    """Open a draft run; the pay period must run forwards."""
    cleaned = clean_fields(values, _RUN_SPECS, partial=False)
    require_present(cleaned, "payroll_run", "code")
    start = parse_date("period_start", period_start)
    finish = parse_date("period_end", period_end)
    if finish < start:
        raise conflict("payroll_period_invalid", "period must end on or after it starts")
    row = {
        **cleaned,
        "period_start": start.isoformat(),
        "period_end": finish.isoformat(),
        "status": "draft",
    }
    return _RUNS.create(conn, row, actor, now, unique_field="code")


def _run_guard(conn: Conn, run: PayrollRun, target: str, extra: dict[str, Any]) -> None:
    if target == "approved":
        counted = query_dicts(
            conn,
            "SELECT COUNT(*) AS lines FROM payslip_lines WHERE run_id = ?",
            (run.id,),
        )[0]
        if int(counted["lines"]) == 0:
            raise conflict("payroll_run_empty", "a run with no payslip lines cannot be approved")


set_run_status = status_setter(
    "payroll_runs", "payroll_run", get_run, RUN_STATUSES, RUN_TRANSITIONS, guard=_run_guard
)

LINE_STATUSES = ("pending", "paid", "void")


@dataclass(frozen=True)
class PayslipLine(TimestampedRecord):
    run_id: int
    person_id: int
    contract_id: int | None
    gross_cents: int
    deductions_cents: int
    net_cents: int
    status: str
    notes: str


_LINES = Family("payslip_lines", PayslipLine, "payslip_line")
_LINE_SPECS: dict[str, FieldSpec] = {
    "gross_cents": _PAY_MONEY,
    "deductions_cents": _PAY_MONEY,
    "notes": ("optional_text", 500),
}
get_line = _LINES.get
update_line = _LINES.updater({"notes": ("optional_text", 500)})
list_lines = _LINES.child_lister(get_run, "run_id", "id", LINE_STATUSES)


def add_line(
    conn: Conn,
    run_id: int,
    person_id: int,
    *,
    actor: str,
    contract_id: int | None = None,
    now: Stamp = None,
    **values: Any,
) -> PayslipLine:
    """Add a line to a draft run; net is gross minus deductions."""
    cleaned = clean_fields(values, _LINE_SPECS, partial=False)
    gross = int(cleaned.get("gross_cents") or 0)
    deductions = int(cleaned.get("deductions_cents") or 0)
    if deductions > gross:
        raise conflict("payroll_deductions_exceed", "deductions cannot exceed gross pay")
    with mutation(conn, actor, now):
        run = get_run(conn, run_id)
        if run.status not in ("draft", "calculated"):
            raise conflict("payroll_run_locked", "lines cannot change after approval")
        get_person(conn, person_id)
        if contract_id is not None:
            contract = get_contract(conn, contract_id)
            if contract.person_id != person_id:
                raise conflict("payroll_contract_mismatch", "contract belongs to another person")
        row = {
            **cleaned,
            "run_id": run_id,
            "person_id": person_id,
            "contract_id": contract_id,
            "gross_cents": gross,
            "deductions_cents": deductions,
            "net_cents": gross - deductions,
            "status": "pending",
        }
        return _LINES.create(conn, row, actor, now)


def run_totals(conn: Conn, run_id: int) -> dict[str, Any]:
    """Gross, deductions, and net for one run."""
    run = get_run(conn, run_id)
    totals = query_dicts(
        conn,
        """
        SELECT COUNT(*) AS lines,
               COALESCE(SUM(gross_cents), 0) AS gross_cents,
               COALESCE(SUM(deductions_cents), 0) AS deductions_cents,
               COALESCE(SUM(net_cents), 0) AS net_cents,
               COUNT(DISTINCT person_id) AS people
        FROM payslip_lines WHERE run_id = ? AND status != 'void'
        """,
        (run_id,),
    )[0]
    totals["run_id"] = run.id
    totals["code"] = run.code
    totals["status"] = run.status
    return totals


def person_pay_history(conn: Conn, person_id: int) -> list[dict[str, Any]]:
    """Every payslip line for one person, newest period first."""
    get_person(conn, person_id)
    return query_dicts(
        conn,
        """
        SELECT l.id AS line_id, r.code AS run_code,
               r.period_start, r.period_end,
               l.gross_cents, l.deductions_cents, l.net_cents,
               l.status
        FROM payslip_lines l
        JOIN payroll_runs r ON r.id = l.run_id
        WHERE l.person_id = ?
        ORDER BY r.period_start DESC, l.id DESC
        """,
        (person_id,),
    )
