"""CLI leaves for funding families: grants, donors, donations.

Split from the finance leaves so the ledger families
(accounts, journals, invoices, bills, payments) and the
funding families each stay under the module size cap.
"""

from __future__ import annotations

from promptbook import donors, grants
from promptbook.cli_core import actor_call, record_handler
from promptbook.cli_register import register_family_leaves, stateful_leaves
from promptbook.cli_report_leaves import plain_report_leaf
from promptbook.cli_specs import CODE, ID, NAME, NOTES, ArgSpec, Leaf, args_with

_GRANT: tuple[ArgSpec, ...] = (
    CODE,
    ("funder", "text", None),
    ("amount_cents", "text", None),
    ("purpose", "text", None),
    NOTES,
)

GRANT_LEAVES: tuple[Leaf, ...] = stateful_leaves(
    entity="grant",
    specs=_GRANT,
    creator=grants.create_grant,
    lister=grants.list_grants,
    getter=grants.get_grant,
    updater=grants.update_grant,
    statuses=grants.STATUSES,
    setter=grants.set_grant_status,
    list_fields=("id", "code", "funder", "amount_cents", "received_cents", "status"),
    add_specs=(
        ("production_id", "int", None),
        ("restricted", "flag", None),
        ("applied_on", "text", None),
    ),
    add_required=("code", "funder"),
)

GRANT_REPORT_LEAVES: tuple[Leaf, ...] = (
    (
        "receive",
        "receive a grant tranche",
        record_handler(
            lambda a, c: actor_call(grants.receive_grant, c, a.id, amount_cents=a.amount_cents)
        ),
        args_with((("amount_cents", "text", None),), ID, required=("id", "amount_cents")),
    ),
    plain_report_leaf(
        "summary",
        "funding summary",
        grants.funding_summary,
        ("restricted", "grants", "awarded_cents", "received_cents", "outstanding_cents"),
    ),
)


_DONOR: tuple[ArgSpec, ...] = (
    NAME,
    ("email", "text", None),
    ("kind", "choice", donors.KINDS),
    NOTES,
)

DONOR_LEAVES: tuple[Leaf, ...] = register_family_leaves(
    entity="donor",
    specs=_DONOR,
    creator=donors.create_donor,
    lister=donors.list_donors,
    getter=donors.get_donor,
    updater=donors.update_donor,
    set_active=donors.set_donor_active,
    list_fields=("id", "name", "email", "kind", "active"),
    add_required=("name",),
    choice_field="kind",
    choice_values=donors.KINDS,
    extra=(
        plain_report_leaf(
            "totals",
            "donor totals",
            donors.donor_totals,
            ("donor_id", "donor_name", "donations", "total_cents"),
        ),
    ),
)
