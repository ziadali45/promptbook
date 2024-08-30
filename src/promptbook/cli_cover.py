"""CLI leaves for cover: gift vouchers and insurance.

Split from the company leaves module at the cover seam:
auditions and payroll stay in ``cli_company``.
"""

from __future__ import annotations

from promptbook import insurance, vouchers
from promptbook.cli_core import list_result
from promptbook.cli_core import require_conn as _conn
from promptbook.cli_register import child_leaves, stateful_leaves
from promptbook.cli_report_leaves import action_leaf, as_of_report_leaf
from promptbook.cli_specs import CODE, NOTES, ArgSpec, Leaf, args_with, defaulted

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
        action_leaf(
            "redeem",
            "redeem part of a voucher",
            vouchers.redeem_voucher,
            (
                ("redeemed_on", "text", None),
                ("amount_cents", "text", None),
                ("performance_id", "int", None),
            ),
            required=("redeemed_on", "amount_cents"),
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
        action_leaf(
            "settle",
            "settle a claim",
            insurance.settle_claim,
            (("settled_cents", "int", None),),
        ),
    ),
)
