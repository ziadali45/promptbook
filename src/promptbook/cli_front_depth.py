"""CLI leaves for wardrobe and front-of-house depth.

Split from cli_show_depth so each leaf table stays
reviewable; all register under productions.
"""

from __future__ import annotations

from promptbook import (
    cloakroom,
    costume_laundry,
    design_approvals,
    dressing_rooms,
    first_aid,
    follow_spots,
    guest_list,
    headset_loans,
    interval_orders,
    prop_repairs,
    quick_changes,
    script_versions,
    stage_door,
    ticket_exchanges,
)
from promptbook.cli_core import actor_call, record_handler, require_conn
from promptbook.cli_specs import ID_ARGS, Leaf, args_with

FRONT_DEPTH_LEAVES: tuple[Leaf, ...] = (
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
