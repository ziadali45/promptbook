"""CLI leaves for company operations: auditions, payroll, vouchers."""

from __future__ import annotations

from promptbook import auditions, insurance, literary, payroll, vouchers
from promptbook.cli_core import actor_call, list_result, record_handler
from promptbook.cli_core import require_conn as _conn
from promptbook.cli_register import child_leaves, stateful_leaves
from promptbook.cli_report_leaves import as_of_report_leaf, id_report_leaf, plain_report_leaf
from promptbook.cli_specs import (
    CODE,
    ID,
    ID_ARGS,
    NAME,
    NOTES,
    ArgSpec,
    Leaf,
    args_with,
    defaulted,
)

_SESSION: tuple[ArgSpec, ...] = (
    ("venue", "text", None),
    ("panel", "text", None),
    ("capacity", "int", None),
    NOTES,
)

SESSION_LEAVES: tuple[Leaf, ...] = child_leaves(
    entity="audition session",
    specs=_SESSION,
    creator=auditions.create_session,
    lister=auditions.list_sessions,
    getter=auditions.get_session,
    updater=auditions.update_session,
    statuses=auditions.SESSION_STATUSES,
    setter=auditions.set_session_status,
    list_fields=("id", "session_on", "starts_at", "ends_at", "venue", "capacity", "status"),
    add_specs=(
        ("session_on", "text", None),
        ("starts_at", "text", None),
        ("ends_at", "text", None),
        ("role_id", "int", None),
    ),
    add_required=("session_on", "starts_at", "ends_at"),
    extra=(
        id_report_leaf(
            "summary",
            "session counts for a production",
            auditions.session_summary,
            ("session_id", "session_on", "capacity", "auditionees", "seen", "offered"),
        ),
        id_report_leaf(
            "board",
            "decision board for a production",
            auditions.decision_board,
            ("auditionee_id", "name", "score", "decision", "role_name"),
        ),
    ),
)


_AUDITIONEE: tuple[ArgSpec, ...] = (
    NAME,
    ("email", "text", None),
    NOTES,
)

AUDITIONEE_LEAVES: tuple[Leaf, ...] = child_leaves(
    entity="auditionee",
    specs=_AUDITIONEE,
    creator=auditions.book_auditionee,
    lister=auditions.list_auditionees,
    getter=auditions.get_auditionee,
    updater=auditions.update_auditionee,
    statuses=auditions.AUDITIONEE_STATUSES,
    setter=auditions.set_auditionee_status,
    list_fields=("id", "name", "slot_at", "status", "score", "decision"),
    add_specs=(("slot_at", "text", None), ("person_id", "int", None)),
    add_required=("name",),
    extra=(
        (
            "score",
            "score a seen auditionee",
            record_handler(lambda a, c: actor_call(auditions.record_score, c, a.id, score=a.score)),
            args_with((("score", "int", None),), ID, required=("id", "score")),
        ),
        (
            "decide",
            "record a casting decision",
            record_handler(
                lambda a, c: actor_call(auditions.record_decision, c, a.id, decision=a.decision)
            ),
            args_with(
                (("decision", "choice", auditions.DECISIONS),),
                ID,
                required=("id", "decision"),
            ),
        ),
    ),
)


_RUN: tuple[ArgSpec, ...] = (CODE, NOTES)

PAYROLL_RUN_LEAVES: tuple[Leaf, ...] = stateful_leaves(
    entity="payroll run",
    specs=_RUN,
    creator=payroll.create_run,
    lister=payroll.list_runs,
    getter=payroll.get_run,
    updater=payroll.update_run,
    statuses=payroll.RUN_STATUSES,
    setter=payroll.set_run_status,
    list_fields=("id", "code", "period_start", "period_end", "status"),
    add_specs=(("period_start", "text", None), ("period_end", "text", None)),
    add_required=("code", "period_start", "period_end"),
    extra=(
        (
            "totals",
            "payroll run totals",
            lambda a, c: payroll.run_totals(_conn(c), a.id),
            ID_ARGS,
        ),
        id_report_leaf(
            "history",
            "pay history for a person",
            payroll.person_pay_history,
            ("line_id", "run_code", "period_start", "net_cents", "status"),
        ),
    ),
)

_LINE: tuple[ArgSpec, ...] = (
    ("gross_cents", "text", None),
    ("deductions_cents", "text", None),
    NOTES,
)

PAYSLIP_LEAVES: tuple[Leaf, ...] = child_leaves(
    entity="payslip line",
    specs=_LINE,
    creator=payroll.add_line,
    lister=payroll.list_lines,
    getter=payroll.get_line,
    updater=payroll.update_line,
    list_fields=("id", "person_id", "gross_cents", "deductions_cents", "net_cents", "status"),
    add_specs=(("person_id", "int", None), ("contract_id", "int", None)),
    add_required=("person_id",),
)


_VOUCHER: tuple[ArgSpec, ...] = (
    CODE,
    ("face_cents", "text", None),
    ("purchaser", "text", None),
    NOTES,
)

VOUCHER_LEAVES: tuple[Leaf, ...] = stateful_leaves(
    entity="gift voucher",
    specs=_VOUCHER,
    creator=vouchers.issue_voucher,
    lister=vouchers.list_vouchers,
    getter=vouchers.get_voucher,
    updater=vouchers.update_voucher,
    statuses=vouchers.VOUCHER_STATUSES,
    setter=vouchers.set_voucher_status,
    list_fields=("id", "code", "face_cents", "balance_cents", "expires_on", "status"),
    add_specs=(("issued_on", "text", None), ("expires_on", "text", None)),
    add_required=("code", "face_cents", "issued_on"),
    extra=(
        (
            "redeem",
            "redeem part of a voucher",
            record_handler(
                lambda a, c: actor_call(
                    vouchers.redeem_voucher,
                    c,
                    a.id,
                    redeemed_on=a.redeemed_on,
                    performance_id=a.performance_id,
                    amount_cents=a.amount_cents,
                )
            ),
            args_with(
                (
                    ("redeemed_on", "text", None),
                    ("amount_cents", "text", None),
                    ("performance_id", "int", None),
                ),
                ID,
                required=("id", "redeemed_on", "amount_cents"),
            ),
        ),
        as_of_report_leaf(
            "liability",
            "outstanding voucher liability",
            lambda conn, as_of: [vouchers.voucher_liability(conn, as_of=as_of)],
            ("vouchers", "liability_cents", "expired_balance_cents", "spent_cents"),
        ),
    ),
)


_POLICY: tuple[ArgSpec, ...] = (
    CODE,
    ("insurer", "text", None),
    ("kind", "choice", insurance.POLICY_KINDS),
    ("cover_cents", "text", None),
    ("premium_cents", "text", None),
    NOTES,
)

POLICY_LEAVES: tuple[Leaf, ...] = stateful_leaves(
    entity="insurance policy",
    specs=_POLICY,
    creator=insurance.create_policy,
    lister=insurance.list_policies,
    getter=insurance.get_policy,
    updater=insurance.update_policy,
    statuses=insurance.POLICY_STATUSES,
    setter=insurance.set_policy_status,
    list_fields=("id", "code", "insurer", "kind", "ends_on", "status"),
    add_specs=(("starts_on", "text", None), ("ends_on", "text", None)),
    add_required=("code", "insurer", "kind", "starts_on", "ends_on"),
    extra=(
        (
            "expiring",
            "policies expiring soon",
            lambda a, c: list_result(
                insurance.expiring_policies(
                    _conn(c), as_of=a.as_of, within_days=defaulted(a.within_days, 60)
                ),
                ("policy_id", "code", "insurer", "kind", "ends_on"),
            ),
            args_with(
                (("as_of", "text", None), ("within_days", "int", None)),
                required=("as_of",),
            ),
        ),
    ),
)

_CLAIM: tuple[ArgSpec, ...] = (("amount_cents", "text", None), NOTES)

CLAIM_LEAVES: tuple[Leaf, ...] = child_leaves(
    entity="insurance claim",
    specs=_CLAIM,
    creator=insurance.open_claim,
    lister=insurance.list_claims,
    getter=insurance.get_claim,
    updater=insurance.update_claim,
    statuses=insurance.CLAIM_STATUSES,
    setter=insurance.set_claim_status,
    list_fields=("id", "incident_on", "amount_cents", "settled_cents", "status"),
    add_specs=(
        ("claimed_on", "text", None),
        ("incident_on", "text", None),
        ("production_id", "int", None),
    ),
    add_required=("claimed_on", "incident_on", "amount_cents"),
    extra=(
        (
            "settle",
            "settle a claim",
            record_handler(
                lambda a, c: actor_call(
                    insurance.settle_claim, c, a.id, settled_cents=a.settled_cents
                )
            ),
            args_with((("settled_cents", "int", None),), ID, required=("id", "settled_cents")),
        ),
    ),
)


_SUBMISSION: tuple[ArgSpec, ...] = (
    CODE,
    ("title", "text", None),
    ("writer", "text", None),
    ("cast_size", "int", None),
    ("running_minutes", "int", None),
    NOTES,
)

SUBMISSION_LEAVES: tuple[Leaf, ...] = stateful_leaves(
    entity="script submission",
    specs=_SUBMISSION,
    creator=literary.log_submission,
    lister=literary.list_submissions,
    getter=literary.get_submission,
    updater=literary.update_submission,
    statuses=literary.SUBMISSION_STATUSES,
    setter=literary.set_submission_status,
    list_fields=("id", "code", "title", "writer", "submitted_on", "status"),
    add_specs=(("submitted_on", "text", None),),
    add_required=("code", "title", "writer", "submitted_on"),
    extra=(
        plain_report_leaf(
            "board",
            "submissions ranked by reader score",
            literary.submission_board,
            ("submission_id", "code", "title", "status", "reports", "mean_score"),
        ),
        as_of_report_leaf(
            "stale",
            "long-waiting submissions",
            lambda conn, as_of: literary.stale_submissions(conn, as_of=as_of),
            ("submission_id", "code", "title", "submitted_on", "status"),
        ),
    ),
)

_REPORT: tuple[ArgSpec, ...] = (
    ("reader", "text", None),
    ("score", "int", None),
    ("recommendation", "choice", literary.RECOMMENDATIONS),
    ("summary", "text", None),
    NOTES,
)

READER_REPORT_LEAVES: tuple[Leaf, ...] = child_leaves(
    entity="reader report",
    specs=_REPORT,
    creator=literary.add_report,
    lister=literary.list_reports,
    getter=literary.get_report,
    updater=literary.update_report,
    list_fields=("id", "reader", "reported_on", "score", "recommendation"),
    add_specs=(("reported_on", "text", None),),
    add_required=("reader", "reported_on"),
)
