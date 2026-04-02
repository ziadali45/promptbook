"""CLI leaves for core depth: waitlist, transfers, credits."""

from __future__ import annotations

from promptbook import (
    bank_deposits,
    box_floats,
    box_office_reports,
    budget_reports,
    budget_transfers,
    card_settlements,
    cast_changes,
    cloakroom,
    costume_laundry,
    credit_notes,
    design_approvals,
    director_notes,
    dressing_rooms,
    expense_claims,
    finance_reports,
    first_aid,
    follow_spots,
    guest_list,
    headset_loans,
    house_reports,
    interval_orders,
    ledger_reports,
    performance_reports,
    period_closes,
    petty_cash,
    production_reports,
    programme_prints,
    prop_repairs,
    quick_changes,
    receivables_reports,
    rehearsal_reports,
    script_versions,
    stage_door,
    ticket_exchanges,
    waitlist,
)
from promptbook.cli_core import actor_call, page_handler, record_handler, require_conn
from promptbook.cli_specs import ID_ARGS, Leaf, args_with

_PERF = ("performance_id", "int", None)
WAITLIST_LEAVES: tuple[Leaf, ...] = (
    (
        "waitlist-join",
        "join a performance waitlist",
        record_handler(
            lambda a, c: actor_call(
                waitlist.join_waitlist,
                c,
                a.performance_id,
                buyer_email=a.buyer_email,
                buyer_name=a.buyer_name or "",
                quantity=a.quantity or 1,
                joined_on=a.joined_on,
            )
        ),
        args_with(
            (
                _PERF,
                ("buyer_email", "text", None),
                ("buyer_name", "text", None),
                ("quantity", "int", None),
                ("joined_on", "text", None),
            ),
            required=("performance_id", "buyer_email", "joined_on"),
        ),
    ),
    (
        "waitlist-list",
        "list a performance waitlist",
        page_handler(
            lambda a, c, limit, offset: waitlist.list_waitlist(
                c, a.performance_id, limit=limit, offset=offset
            ),
            ("id", "buyer_email", "quantity", "status", "joined_on"),
        ),
        args_with(
            (_PERF, ("limit", "int", None), ("offset", "int", None)),
            required=("performance_id",),
        ),
    ),
    (
        "waitlist-offer",
        "offer seats to the longest-waiting buyer",
        record_handler(
            lambda a, c: actor_call(
                waitlist.offer_next_waitlist, c, a.performance_id, offered_on=a.offered_on
            )
        ),
        args_with((_PERF, ("offered_on", "text", None)), required=("performance_id", "offered_on")),
    ),
    (
        "waitlist-leave",
        "remove a buyer from the waitlist",
        record_handler(lambda a, c: actor_call(waitlist.leave_waitlist, c, a.id)),
        ID_ARGS,
    ),
)

BUDGET_TRANSFER_LEAVES: tuple[Leaf, ...] = (
    (
        "transfer",
        "move planned budget between lines",
        record_handler(
            lambda a, c: actor_call(
                budget_transfers.transfer_budget,
                c,
                a.from_line_id,
                a.to_line_id,
                amount_cents=a.amount_cents,
                transferred_on=a.transferred_on,
                reason=a.reason or "",
            )
        ),
        args_with(
            (
                ("from_line_id", "int", None),
                ("to_line_id", "int", None),
                ("amount_cents", "int", None),
                ("transferred_on", "text", None),
                ("reason", "text", None),
            ),
            required=("from_line_id", "to_line_id", "amount_cents", "transferred_on"),
        ),
    ),
)

CREDIT_LEAVES: tuple[Leaf, ...] = (
    (
        "credit-note",
        "issue a credit note against an invoice",
        record_handler(
            lambda a, c: actor_call(
                credit_notes.issue_credit_note,
                c,
                a.invoice_id,
                amount_cents=a.amount_cents,
                issued_on=a.issued_on,
                reason=a.reason or "",
            )
        ),
        args_with(
            (
                ("invoice_id", "int", None),
                ("amount_cents", "int", None),
                ("issued_on", "text", None),
                ("reason", "text", None),
            ),
            required=("invoice_id", "amount_cents", "issued_on"),
        ),
    ),
)

PERIOD_LEAVES: tuple[Leaf, ...] = (
    (
        "close-period",
        "close a ledger month",
        record_handler(
            lambda a, c: actor_call(
                period_closes.close_period, c, period=a.period, closed_on=a.closed_on
            )
        ),
        args_with(
            (("period", "text", None), ("closed_on", "text", None)),
            required=("period", "closed_on"),
        ),
    ),
    (
        "reopen-period",
        "reopen a closed ledger month",
        record_handler(lambda a, c: actor_call(period_closes.reopen_period, c, a.period)),
        args_with((("period", "text", None),), required=("period",)),
    ),
)

CORE_REPORT_LEAVES: tuple[Leaf, ...] = (
    (
        "health",
        "production health signals",
        record_handler(
            lambda a, c: production_reports.production_health(require_conn(c), a.id, as_of=a.as_of)
        ),
        args_with(
            (("id", "int", None), ("as_of", "text", None)),
            required=("id", "as_of"),
        ),
    ),
    (
        "cash-position",
        "production cash position",
        record_handler(
            lambda a, c: finance_reports.production_cash_position(require_conn(c), a.id)
        ),
        ID_ARGS,
    ),
    (
        "daily-takings",
        "takings per selling day",
        record_handler(
            lambda a, c: box_office_reports.daily_takings(
                require_conn(c), since=a.since, until=a.until
            )
        ),
        args_with(
            (("since", "text", None), ("until", "text", None)),
            required=("since", "until"),
        ),
    ),
    (
        "matinee-split",
        "matinee versus evening balance",
        record_handler(
            lambda a, c: performance_reports.matinee_evening_split(require_conn(c), a.id)
        ),
        ID_ARGS,
    ),
    (
        "concentration",
        "budget category concentration",
        record_handler(lambda a, c: budget_reports.category_concentration(require_conn(c), a.id)),
        ID_ARGS,
    ),
    (
        "call-times",
        "rehearsal call time pattern",
        record_handler(lambda a, c: rehearsal_reports.call_time_pattern(require_conn(c), a.id)),
        ID_ARGS,
    ),
    (
        "repeat-rate",
        "buyer repeat rate in a window",
        record_handler(
            lambda a, c: box_office_reports.buyer_repeat_rate(
                require_conn(c), since=a.since, until=a.until
            )
        ),
        args_with(
            (("since", "text", None), ("until", "text", None)),
            required=("since", "until"),
        ),
    ),
    (
        "invoice-bands",
        "open invoices by size band",
        record_handler(lambda a, c: receivables_reports.invoice_size_bands(require_conn(c))),
        args_with(()),
    ),
    (
        "posting-weekdays",
        "journal postings by weekday",
        record_handler(lambda a, c: ledger_reports.posting_weekday_pattern(require_conn(c))),
        args_with(()),
    ),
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
    (
        "laundry-send",
        "send a costume to laundry",
        record_handler(
            lambda a, c: actor_call(
                costume_laundry.send_costume_laundry,
                c,
                a.costume_id,
                sent_on=a.sent_on,
                cost_cents=a.cost_cents or 0,
                cleaner=a.cleaner or "",
            )
        ),
        args_with(
            (
                ("costume_id", "int", None),
                ("sent_on", "text", None),
                ("cost_cents", "text", None),
                ("cleaner", "text", None),
            ),
            required=("costume_id", "sent_on"),
        ),
    ),
    (
        "laundry-turnaround",
        "laundry turnaround summary",
        record_handler(lambda a, c: costume_laundry.laundry_turnaround(require_conn(c))),
        args_with(()),
    ),
    (
        "prop-repair",
        "report a prop fault",
        record_handler(
            lambda a, c: actor_call(
                prop_repairs.report_prop_repair,
                c,
                a.prop_id,
                reported_on=a.reported_on,
                fault=a.fault,
                repairer=a.repairer or "",
            )
        ),
        args_with(
            (
                ("prop_id", "int", None),
                ("reported_on", "text", None),
                ("fault", "text", None),
                ("repairer", "text", None),
            ),
            required=("prop_id", "reported_on", "fault"),
        ),
    ),
    (
        "prop-repair-summary",
        "prop repair summary",
        record_handler(lambda a, c: prop_repairs.prop_repair_summary(require_conn(c))),
        args_with(()),
    ),
    (
        "script-version",
        "issue a script version",
        record_handler(
            lambda a, c: actor_call(
                script_versions.issue_script_version,
                c,
                a.id,
                version_label=a.version_label,
                issued_on=a.issued_on,
                page_count=a.page_count or 0,
                change_summary=a.change_summary or "",
            )
        ),
        args_with(
            (
                ("id", "int", None),
                ("version_label", "text", None),
                ("issued_on", "text", None),
                ("page_count", "int", None),
                ("change_summary", "text", None),
            ),
            required=("id", "version_label", "issued_on"),
        ),
    ),
    (
        "script-summary",
        "script version summary",
        record_handler(lambda a, c: script_versions.script_version_summary(require_conn(c), a.id)),
        ID_ARGS,
    ),
    (
        "design-approve",
        "approve a design area",
        record_handler(
            lambda a, c: actor_call(
                design_approvals.approve_design,
                c,
                a.id,
                area=a.area,
                approved_on=a.approved_on,
                budget_cents=a.budget_cents or 0,
            )
        ),
        args_with(
            (
                ("id", "int", None),
                ("area", "text", None),
                ("approved_on", "text", None),
                ("budget_cents", "text", None),
            ),
            required=("id", "area", "approved_on"),
        ),
    ),
    (
        "design-summary",
        "design approval summary",
        record_handler(
            lambda a, c: design_approvals.design_approval_summary(require_conn(c), a.id)
        ),
        ID_ARGS,
    ),
    (
        "interval-order",
        "place an interval order",
        record_handler(
            lambda a, c: actor_call(
                interval_orders.place_interval_order,
                c,
                a.performance_id,
                customer=a.customer,
                items=a.items,
                total_cents=a.total_cents or 0,
            )
        ),
        args_with(
            (
                ("performance_id", "int", None),
                ("customer", "text", None),
                ("items", "text", None),
                ("total_cents", "text", None),
            ),
            required=("performance_id", "customer", "items"),
        ),
    ),
    (
        "interval-summary",
        "interval order summary",
        record_handler(
            lambda a, c: interval_orders.interval_order_summary(require_conn(c), a.performance_id)
        ),
        args_with((("performance_id", "int", None),), required=("performance_id",)),
    ),
    (
        "ticket-exchange",
        "exchange tickets to another performance",
        record_handler(
            lambda a, c: actor_call(
                ticket_exchanges.exchange_tickets,
                c,
                a.sale_id,
                a.to_performance_id,
                exchanged_on=a.exchanged_on,
                fee_cents=a.fee_cents or 0,
            )
        ),
        args_with(
            (
                ("sale_id", "int", None),
                ("to_performance_id", "int", None),
                ("exchanged_on", "text", None),
                ("fee_cents", "text", None),
            ),
            required=("sale_id", "to_performance_id", "exchanged_on"),
        ),
    ),
    (
        "exchange-summary",
        "ticket exchange summary",
        record_handler(lambda a, c: ticket_exchanges.exchange_summary(require_conn(c), a.id)),
        ID_ARGS,
    ),
    (
        "cloakroom-check",
        "check a cloakroom item",
        record_handler(
            lambda a, c: actor_call(
                cloakroom.check_cloakroom_item,
                c,
                a.performance_id,
                ticket_number=a.ticket_number,
                items=a.items or "",
                fee_cents=a.fee_cents or 0,
            )
        ),
        args_with(
            (
                ("performance_id", "int", None),
                ("ticket_number", "text", None),
                ("items", "text", None),
                ("fee_cents", "text", None),
            ),
            required=("performance_id", "ticket_number"),
        ),
    ),
    (
        "cloakroom-summary",
        "cloakroom summary",
        record_handler(lambda a, c: cloakroom.cloakroom_summary(require_conn(c), a.performance_id)),
        args_with((("performance_id", "int", None),), required=("performance_id",)),
    ),
    (
        "quick-change",
        "plan a quick change",
        record_handler(
            lambda a, c: actor_call(
                quick_changes.plan_quick_change,
                c,
                a.id,
                a.person_id,
                from_costume=a.from_costume,
                to_costume=a.to_costume,
                scene_ref=a.scene_ref or "",
                allowed_seconds=a.allowed_seconds or 60,
                dresser=a.dresser or "",
            )
        ),
        args_with(
            (
                ("id", "int", None),
                ("person_id", "int", None),
                ("from_costume", "text", None),
                ("to_costume", "text", None),
                ("scene_ref", "text", None),
                ("allowed_seconds", "int", None),
                ("dresser", "text", None),
            ),
            required=("id", "person_id", "from_costume", "to_costume"),
        ),
    ),
    (
        "quick-change-summary",
        "quick change summary",
        record_handler(lambda a, c: quick_changes.quick_change_summary(require_conn(c), a.id)),
        ID_ARGS,
    ),
    (
        "dressing-room",
        "assign a dressing room mirror",
        record_handler(
            lambda a, c: actor_call(
                dressing_rooms.assign_dressing_room,
                c,
                a.id,
                a.person_id,
                room=a.room,
                mirror_number=a.mirror_number or 0,
            )
        ),
        args_with(
            (
                ("id", "int", None),
                ("person_id", "int", None),
                ("room", "text", None),
                ("mirror_number", "int", None),
            ),
            required=("id", "person_id", "room"),
        ),
    ),
    (
        "dressing-room-summary",
        "dressing room summary",
        record_handler(lambda a, c: dressing_rooms.dressing_room_summary(require_conn(c), a.id)),
        ID_ARGS,
    ),
    (
        "guest-add",
        "add a guest to the door list",
        record_handler(
            lambda a, c: actor_call(
                guest_list.add_guest,
                c,
                a.performance_id,
                guest_name=a.guest_name,
                host=a.host or "",
                seats=a.seats or 1,
            )
        ),
        args_with(
            (
                ("performance_id", "int", None),
                ("guest_name", "text", None),
                ("host", "text", None),
                ("seats", "int", None),
            ),
            required=("performance_id", "guest_name"),
        ),
    ),
    (
        "guest-summary",
        "guest list summary",
        record_handler(
            lambda a, c: guest_list.guest_list_summary(require_conn(c), a.performance_id)
        ),
        args_with((("performance_id", "int", None),), required=("performance_id",)),
    ),
    (
        "follow-spot",
        "assign a follow spot operator",
        record_handler(
            lambda a, c: actor_call(
                follow_spots.assign_follow_spot,
                c,
                a.performance_id,
                operator_name=a.operator_name,
                position=a.position or "",
                target_role=a.target_role or "",
            )
        ),
        args_with(
            (
                ("performance_id", "int", None),
                ("operator_name", "text", None),
                ("position", "text", None),
                ("target_role", "text", None),
            ),
            required=("performance_id", "operator_name"),
        ),
    ),
    (
        "follow-spot-summary",
        "follow spot summary",
        record_handler(
            lambda a, c: follow_spots.follow_spot_summary(require_conn(c), a.performance_id)
        ),
        args_with((("performance_id", "int", None),), required=("performance_id",)),
    ),
    (
        "stage-door-signin",
        "sign a company member in",
        record_handler(
            lambda a, c: actor_call(
                stage_door.sign_in_stage_door,
                c,
                a.performance_id,
                a.person_id,
                signed_in_at=a.signed_in_at,
            )
        ),
        args_with(
            (
                ("performance_id", "int", None),
                ("person_id", "int", None),
                ("signed_in_at", "text", None),
            ),
            required=("performance_id", "person_id", "signed_in_at"),
        ),
    ),
    (
        "stage-door-summary",
        "stage door summary",
        record_handler(
            lambda a, c: stage_door.stage_door_summary(require_conn(c), a.performance_id)
        ),
        args_with((("performance_id", "int", None),), required=("performance_id",)),
    ),
    (
        "headset-loan",
        "loan an access headset",
        record_handler(
            lambda a, c: actor_call(
                headset_loans.loan_headset,
                c,
                a.performance_id,
                headset_number=a.headset_number,
                borrower=a.borrower or "",
                kind=a.kind or "hearing_loop",
                deposit_cents=a.deposit_cents or 0,
            )
        ),
        args_with(
            (
                ("performance_id", "int", None),
                ("headset_number", "text", None),
                ("borrower", "text", None),
                ("kind", "text", None),
                ("deposit_cents", "text", None),
            ),
            required=("performance_id", "headset_number"),
        ),
    ),
    (
        "headset-summary",
        "headset loan summary",
        record_handler(
            lambda a, c: headset_loans.headset_loan_summary(require_conn(c), a.performance_id)
        ),
        args_with((("performance_id", "int", None),), required=("performance_id",)),
    ),
    (
        "first-aid",
        "report a first aid incident",
        record_handler(
            lambda a, c: actor_call(
                first_aid.report_first_aid,
                c,
                a.performance_id,
                reported_at=a.reported_at,
                location=a.location or "",
                severity=a.severity or "minor",
                treated_by=a.treated_by or "",
            )
        ),
        args_with(
            (
                ("performance_id", "int", None),
                ("reported_at", "text", None),
                ("location", "text", None),
                ("severity", "text", None),
                ("treated_by", "text", None),
            ),
            required=("performance_id", "reported_at"),
        ),
    ),
    (
        "first-aid-summary",
        "first aid summary",
        record_handler(lambda a, c: first_aid.first_aid_summary(require_conn(c), a.performance_id)),
        args_with((("performance_id", "int", None),), required=("performance_id",)),
    ),
)
