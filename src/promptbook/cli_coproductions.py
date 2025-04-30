"""CLI leaves for co-production agreements and settlements."""

from __future__ import annotations

from promptbook import coproductions
from promptbook.cli_register import child_leaves, stateful_leaves
from promptbook.cli_report_leaves import action_leaf, plain_report_leaf
from promptbook.cli_specs import CODE, NOTES, ArgSpec, Leaf

_AGREEMENT: tuple[ArgSpec, ...] = (
    CODE,
    ("partner", "text", None),
    ("share_bp", "int", None),
    ("guarantee_cents", "text", None),
    NOTES,
)

AGREEMENT_LEAVES: tuple[Leaf, ...] = stateful_leaves(
    entity="coproduction agreement",
    specs=_AGREEMENT,
    creator=coproductions.negotiate_agreement,
    lister=coproductions.list_agreements,
    getter=coproductions.get_agreement,
    updater=coproductions.update_agreement,
    statuses=coproductions.AGREEMENT_STATUSES,
    setter=coproductions.set_agreement_status,
    list_fields=(
        "id",
        "code",
        "partner",
        "share_bp",
        "guarantee_cents",
        "recouped_cents",
        "status",
    ),
    add_specs=(("production_id", "int", None), ("signed_on", "text", None)),
    add_required=("code", "partner", "production_id"),
    extra=(
        plain_report_leaf(
            "by-partner",
            "coproduction agreements grouped by partner",
            coproductions.agreements_by_partner,
            ("partner", "agreements", "guarantee_cents", "recouped_cents"),
        ),
    ),
)


_SETTLEMENT: tuple[ArgSpec, ...] = (
    ("gross_cents", "text", None),
    NOTES,
)

SETTLEMENT_LEAVES: tuple[Leaf, ...] = child_leaves(
    entity="coproduction settlement",
    specs=_SETTLEMENT,
    creator=coproductions.record_settlement,
    lister=coproductions.list_settlements,
    getter=coproductions.get_settlement,
    updater=coproductions.update_settlement,
    statuses=coproductions.SETTLEMENT_STATUSES,
    setter=coproductions.set_settlement_status,
    list_fields=("id", "settled_on", "gross_cents", "partner_share_cents", "status"),
    add_specs=(("settled_on", "text", None),),
    add_required=("gross_cents", "settled_on"),
    extra=(
        action_leaf(
            "reverse",
            "reverse a coproduction settlement",
            coproductions.reverse_settlement,
            (),
        ),
        plain_report_leaf(
            "by-year",
            "coproduction settlements grouped by year",
            coproductions.settlements_by_year,
            ("settlement_year", "settlements", "gross_cents", "partner_share_cents"),
        ),
    ),
)
