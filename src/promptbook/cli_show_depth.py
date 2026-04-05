"""CLI leaves for show-day depth registers.

Split from cli_core_depth so neither leaf table grows
past reviewable size; both register under productions.
"""

from __future__ import annotations

from promptbook import (
    bank_deposits,
    box_floats,
    card_settlements,
    cast_changes,
    director_notes,
    expense_claims,
    house_reports,
    petty_cash,
    programme_prints,
)
from promptbook.cli_core import actor_call, record_handler, require_conn
from promptbook.cli_specs import ID_ARGS, Leaf, args_with

SHOW_DEPTH_LEAVES: tuple[Leaf, ...] = (
    (
        "house-report",
        "file a house report for a performance",
        record_handler(
            lambda a, c: actor_call(
                house_reports.file_house_report,
                c,
                a.performance_id,
                house_count=a.house_count,
                reported_on=a.reported_on,
                curtain_delay_minutes=a.curtain_delay_minutes or 0,
                incidents=a.incidents or "",
            )
        ),
        args_with(
            (
                ("performance_id", "int", None),
                ("house_count", "int", None),
                ("reported_on", "text", None),
                ("curtain_delay_minutes", "int", None),
                ("incidents", "text", None),
            ),
            required=("performance_id", "house_count", "reported_on"),
        ),
    ),
    (
        "curtain-delays",
        "curtain delay summary for a production",
        record_handler(lambda a, c: house_reports.curtain_delay_summary(require_conn(c), a.id)),
        ID_ARGS,
    ),
    (
        "cast-change",
        "announce a cover going on",
        record_handler(
            lambda a, c: actor_call(
                cast_changes.announce_cast_change,
                c,
                a.performance_id,
                a.role_id,
                a.person_id,
                announced_on=a.announced_on,
                reason=a.reason or "",
            )
        ),
        args_with(
            (
                ("performance_id", "int", None),
                ("role_id", "int", None),
                ("person_id", "int", None),
                ("announced_on", "text", None),
                ("reason", "text", None),
            ),
            required=("performance_id", "role_id", "person_id", "announced_on"),
        ),
    ),
    (
        "cover-appearances",
        "cover go-ons for a production",
        record_handler(lambda a, c: cast_changes.cover_appearances(require_conn(c), a.id)),
        ID_ARGS,
    ),
    (
        "float-count",
        "count the box office drawer",
        record_handler(
            lambda a, c: actor_call(
                box_floats.count_box_float,
                c,
                a.performance_id,
                opening_float_cents=a.opening_float_cents,
                cash_takings_cents=a.cash_takings_cents,
                counted_cents=a.counted_cents,
                counted_on=a.counted_on,
            )
        ),
        args_with(
            (
                ("performance_id", "int", None),
                ("opening_float_cents", "text", None),
                ("cash_takings_cents", "text", None),
                ("counted_cents", "text", None),
                ("counted_on", "text", None),
            ),
            required=(
                "performance_id",
                "opening_float_cents",
                "cash_takings_cents",
                "counted_cents",
                "counted_on",
            ),
        ),
    ),
    (
        "float-variance",
        "drawer variance for a production",
        record_handler(lambda a, c: box_floats.float_variance(require_conn(c), a.id)),
        ID_ARGS,
    ),
    (
        "director-note",
        "record a director note from rehearsal",
        record_handler(
            lambda a, c: actor_call(
                director_notes.add_director_note,
                c,
                a.rehearsal_id,
                note=a.note,
                person_id=a.person_id,
                priority=a.priority or "normal",
            )
        ),
        args_with(
            (
                ("rehearsal_id", "int", None),
                ("note", "text", None),
                ("person_id", "int", None),
                ("priority", "text", None),
            ),
            required=("rehearsal_id", "note"),
        ),
    ),
    (
        "open-notes",
        "open director notes by person",
        record_handler(lambda a, c: director_notes.open_notes_by_person(require_conn(c), a.id)),
        ID_ARGS,
    ),
    (
        "petty-cash",
        "record a petty cash spend",
        record_handler(
            lambda a, c: actor_call(
                petty_cash.record_petty_cash,
                c,
                a.id,
                spent_on=a.spent_on,
                amount_cents=a.amount_cents,
                category=a.category or "general",
                receipt_ref=a.receipt_ref or "",
            )
        ),
        args_with(
            (
                ("id", "int", None),
                ("spent_on", "text", None),
                ("amount_cents", "text", None),
                ("category", "text", None),
                ("receipt_ref", "text", None),
            ),
            required=("id", "spent_on", "amount_cents"),
        ),
    ),
    (
        "petty-cash-summary",
        "petty cash totals and receipt coverage",
        record_handler(lambda a, c: petty_cash.petty_cash_summary(require_conn(c), a.id)),
        ID_ARGS,
    ),
    (
        "expense-claim",
        "submit an expense claim",
        record_handler(
            lambda a, c: actor_call(
                expense_claims.submit_expense_claim,
                c,
                a.person_id,
                submitted_on=a.submitted_on,
                amount_cents=a.amount_cents,
                production_id=a.id,
                category=a.category or "general",
                receipt_ref=a.receipt_ref or "",
            )
        ),
        args_with(
            (
                ("id", "int", None),
                ("person_id", "int", None),
                ("submitted_on", "text", None),
                ("amount_cents", "text", None),
                ("category", "text", None),
                ("receipt_ref", "text", None),
            ),
            required=("person_id", "submitted_on", "amount_cents"),
        ),
    ),
    (
        "expense-queue",
        "expense claims awaiting decision or payment",
        record_handler(
            lambda a, c: expense_claims.expense_claim_queue(require_conn(c), as_of=a.as_of)
        ),
        args_with((("as_of", "text", None),), required=("as_of",)),
    ),
    (
        "programme-print",
        "record a programme print run",
        record_handler(
            lambda a, c: actor_call(
                programme_prints.record_programme_print,
                c,
                a.performance_id,
                printed_count=a.printed_count,
                distributed_count=a.distributed_count or 0,
                unit_cost_cents=a.unit_cost_cents or 0,
                printed_on=a.printed_on,
            )
        ),
        args_with(
            (
                ("performance_id", "int", None),
                ("printed_count", "int", None),
                ("distributed_count", "int", None),
                ("unit_cost_cents", "text", None),
                ("printed_on", "text", None),
            ),
            required=("performance_id", "printed_count", "printed_on"),
        ),
    ),
    (
        "programme-waste",
        "programme print waste for a production",
        record_handler(lambda a, c: programme_prints.programme_waste(require_conn(c), a.id)),
        ID_ARGS,
    ),
    (
        "bank-deposit",
        "record cash banked from a performance",
        record_handler(
            lambda a, c: actor_call(
                bank_deposits.record_bank_deposit,
                c,
                a.performance_id,
                amount_cents=a.amount_cents,
                deposited_on=a.deposited_on,
                reference=a.reference or "",
            )
        ),
        args_with(
            (
                ("performance_id", "int", None),
                ("amount_cents", "text", None),
                ("deposited_on", "text", None),
                ("reference", "text", None),
            ),
            required=("performance_id", "amount_cents", "deposited_on"),
        ),
    ),
    (
        "unbanked-cash",
        "counted cash not yet banked",
        record_handler(lambda a, c: bank_deposits.unbanked_cash(require_conn(c), a.id)),
        ID_ARGS,
    ),
    (
        "card-settlement",
        "record a card settlement",
        record_handler(
            lambda a, c: actor_call(
                card_settlements.record_card_settlement,
                c,
                a.performance_id,
                gross_cents=a.gross_cents,
                fees_cents=a.fees_cents,
                settled_on=a.settled_on,
                reference=a.reference or "",
            )
        ),
        args_with(
            (
                ("performance_id", "int", None),
                ("gross_cents", "text", None),
                ("fees_cents", "text", None),
                ("settled_on", "text", None),
                ("reference", "text", None),
            ),
            required=("performance_id", "gross_cents", "fees_cents", "settled_on"),
        ),
    ),
    (
        "card-fees",
        "card fee summary for a production",
        record_handler(lambda a, c: card_settlements.card_fee_summary(require_conn(c), a.id)),
        ID_ARGS,
    ),
)
