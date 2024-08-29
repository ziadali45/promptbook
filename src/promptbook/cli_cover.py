"""CLI leaves for cover: gift vouchers and insurance.

Split from the company leaves module at the cover seam:
auditions and payroll stay in ``cli_company``.
"""

from __future__ import annotations

from promptbook import vouchers
from promptbook.cli_register import stateful_leaves
from promptbook.cli_report_leaves import action_leaf, as_of_report_leaf
from promptbook.cli_specs import CODE, NOTES, ArgSpec, Leaf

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
