"""Box-office depth: yield, refunds, exchanges, waitlist."""

from __future__ import annotations

import sqlite3

from conftest import act, make_performance
from promptbook.performances import set_performance_status
from promptbook.ticketing import box_office_yield, create_ticket_type, sell_tickets


def _on_sale(db: sqlite3.Connection) -> tuple[int, int]:
    _box_production, box_performance = make_performance(db)
    act(set_performance_status, db, box_performance, status="on_sale")
    standard = act(
        create_ticket_type,
        db,
        box_performance,
        code="STD",
        name="Standard",
        price_cents="20.00",
    )
    return box_performance, standard.id


def test_box_office_yield(db: sqlite3.Connection) -> None:
    box_performance, type_id = _on_sale(db)
    act(sell_tickets, db, box_performance, type_id, sold_on="2027-02-01", quantity=4)
    act(
        sell_tickets,
        db,
        box_performance,
        type_id,
        sold_on="2027-02-01",
        quantity=1,
        channel="comp",
    )
    figures = box_office_yield(db, box_performance)
    assert figures["sold"] == 5
    assert figures["comp_tickets"] == 1
    assert figures["gross_cents"] == 8000
    assert figures["average_price_cents"] == 2000
    assert figures["revenue_per_seat_cents"] == 800
    assert figures["occupancy_bp"] == 5000


def test_buyer_history_matches_email_case(db: sqlite3.Connection) -> None:
    from promptbook.ticketing import buyer_history

    box_performance, type_id = _on_sale(db)
    act(
        sell_tickets,
        db,
        box_performance,
        type_id,
        sold_on="2027-02-01",
        quantity=2,
        buyer_email="Ada@Example.org",
    )
    history = buyer_history(db, email="ada@example.org")
    assert len(history) == 1
    assert history[0]["quantity"] == 2
    assert history[0]["buyer_email"] == "Ada@Example.org"
    assert buyer_history(db, email="nobody@example.org") == []


def test_refund_queue_after_cancellation(db: sqlite3.Connection) -> None:
    from promptbook.ticketing import refund_queue

    box_performance, type_id = _on_sale(db)
    act(sell_tickets, db, box_performance, type_id, sold_on="2027-02-01", quantity=2)
    assert refund_queue(db, box_performance) == []
    act(set_performance_status, db, box_performance, status="cancelled")
    queue = refund_queue(db, box_performance)
    assert len(queue) == 1
    assert queue[0]["total_cents"] == 4000


def test_partial_refund_splits_sale(db: sqlite3.Connection) -> None:
    from promptbook.ticketing import get_sale, partial_refund, sold_quantity

    box_performance, type_id = _on_sale(db)
    sale = act(sell_tickets, db, box_performance, type_id, sold_on="2027-02-01", quantity=4)
    refunded = act(partial_refund, db, sale.id, quantity=1)
    assert refunded.status == "refunded"
    assert refunded.total_cents == 2000
    assert get_sale(db, sale.id).quantity == 3
    assert sold_quantity(db, box_performance) == 3


def test_group_quote_tiers(db: sqlite3.Connection) -> None:
    from promptbook.ticketing import group_quote

    _box_performance, type_id = _on_sale(db)
    assert group_quote(db, type_id, quantity=5)["total_cents"] == 10000
    assert group_quote(db, type_id, quantity=10)["total_cents"] == 18000
    assert group_quote(db, type_id, quantity=20)["discount_bp"] == 2000


def test_exchange_sale(db: sqlite3.Connection) -> None:
    from promptbook.ticketing import create_ticket_type, exchange_sale, get_sale

    box_performance, type_id = _on_sale(db)
    premium = act(
        create_ticket_type,
        db,
        box_performance,
        code="PREM",
        name="Premium",
        price_cents="30.00",
    )
    sale = act(sell_tickets, db, box_performance, type_id, sold_on="2027-02-01", quantity=2)
    exchanged = act(exchange_sale, db, sale.id, ticket_type_id=premium.id, sold_on="2027-02-05")
    assert exchanged.total_cents == 6000
    assert get_sale(db, sale.id).status == "exchanged"


def test_comp_limit_status(db: sqlite3.Connection) -> None:
    from promptbook.ticketing import comp_limit_status

    box_performance, type_id = _on_sale(db)
    act(
        sell_tickets,
        db,
        box_performance,
        type_id,
        sold_on="2027-02-01",
        quantity=2,
        channel="comp",
    )
    status = comp_limit_status(db, box_performance)
    assert status["comp_tickets"] == 2
    assert status["allowed_comps"] == 1
    assert status["over_limit"] is True


def test_sales_velocity(db: sqlite3.Connection) -> None:
    from promptbook.ticketing import sales_velocity

    box_performance, type_id = _on_sale(db)
    act(sell_tickets, db, box_performance, type_id, sold_on="2027-02-05", quantity=4)
    pace = sales_velocity(db, box_performance, as_of="2027-02-07", days=7)
    assert pace["seats_sold"] == 4
    assert pace["remaining_seats"] == 6
    assert pace["days_to_sell_out"] == 11


def test_top_buyers(db: sqlite3.Connection) -> None:
    from promptbook.ticketing import top_buyers

    evening_id, standard_id = _on_sale(db)
    act(
        sell_tickets,
        db,
        evening_id,
        standard_id,
        sold_on="2027-02-01",
        quantity=3,
        buyer_email="ada@example.org",
        buyer_name="Ada",
    )
    leaders = top_buyers(db)
    assert leaders[0]["buyer_email"] == "ada@example.org"
    assert leaders[0]["spent_cents"] == 6000


def test_join_waitlist(db: sqlite3.Connection) -> None:
    from conftest import raises_code
    from promptbook.waitlist import join_waitlist, list_waitlist

    evening_id, _standard_id = _on_sale(db)
    entry = act(
        join_waitlist,
        db,
        evening_id,
        buyer_email="ada@example.org",
        joined_on="2027-02-10",
        quantity=2,
    )
    assert entry.status == "waiting"
    assert list_waitlist(db, evening_id, status="waiting").total == 1
    with raises_code("already_waitlisted"):
        act(
            join_waitlist,
            db,
            evening_id,
            buyer_email="ADA@example.org",
            joined_on="2027-02-11",
        )


def test_offer_and_leave_waitlist(db: sqlite3.Connection) -> None:
    from promptbook.waitlist import join_waitlist, leave_waitlist, offer_next_waitlist

    evening_id, _standard_id = _on_sale(db)
    first = act(
        join_waitlist, db, evening_id, buyer_email="ada@example.org", joined_on="2027-02-10"
    )
    act(join_waitlist, db, evening_id, buyer_email="bea@example.org", joined_on="2027-02-11")
    offered = act(offer_next_waitlist, db, evening_id, offered_on="2027-02-12")
    assert offered is not None and offered.id == first.id
    assert offered.status == "offered"
    left = act(leave_waitlist, db, first.id)
    assert left.status == "left"


def test_waitlist_depth_and_fulfil(db: sqlite3.Connection) -> None:
    from promptbook.waitlist import (
        fulfil_waitlist,
        join_waitlist,
        offer_next_waitlist,
        waitlist_depth,
    )

    evening_id, _standard_id = _on_sale(db)
    act(
        join_waitlist,
        db,
        evening_id,
        buyer_email="ada@example.org",
        joined_on="2027-02-10",
        quantity=2,
    )
    depth = waitlist_depth(db, evening_id)
    assert depth["waiting"] == 1 and depth["seats_wanted"] == 2
    offered = act(offer_next_waitlist, db, evening_id, offered_on="2027-02-12")
    assert offered is not None
    done = act(fulfil_waitlist, db, offered.id)
    assert done.status == "fulfilled"
    assert waitlist_depth(db, evening_id)["seats_wanted"] == 0


def test_door_list_groups_buyers(db: sqlite3.Connection) -> None:
    from promptbook.box_office_reports import door_list
    from promptbook.ticketing import sell_tickets

    evening_id, standard_id = _on_sale(db)
    act(
        sell_tickets,
        db,
        evening_id,
        standard_id,
        buyer_name="Ada Lovelace",
        buyer_email="ada@example.org",
        quantity=2,
        sold_on="2027-02-01",
    )
    act(
        sell_tickets,
        db,
        evening_id,
        standard_id,
        buyer_name="Ada Lovelace",
        buyer_email="ADA@example.org",
        quantity=1,
        sold_on="2027-02-02",
    )
    rows = door_list(db, evening_id)
    assert len(rows) == 1
    assert rows[0]["tickets"] == 3 and rows[0]["orders"] == 2


def test_advance_sales_curve(db: sqlite3.Connection) -> None:
    from promptbook.box_office_reports import advance_sales_curve
    from promptbook.ticketing import sell_tickets

    evening_id, standard_id = _on_sale(db)
    act(sell_tickets, db, evening_id, standard_id, quantity=2, sold_on="2027-02-01")
    act(sell_tickets, db, evening_id, standard_id, quantity=3, sold_on="2027-02-20")
    curve = advance_sales_curve(db, evening_id)
    assert [row["cumulative_seats"] for row in curve] == [2, 5]
    assert curve[0]["days_before"] > curve[1]["days_before"]


def test_channel_mix(db: sqlite3.Connection) -> None:
    from promptbook.box_office_reports import channel_mix
    from promptbook.performances import get_performance
    from promptbook.ticketing import sell_tickets

    evening_id, standard_id = _on_sale(db)
    act(sell_tickets, db, evening_id, standard_id, quantity=3, sold_on="2027-02-01")
    act(
        sell_tickets,
        db,
        evening_id,
        standard_id,
        quantity=1,
        sold_on="2027-02-01",
        channel="online",
    )
    rows = channel_mix(db, get_performance(db, evening_id).box_production)
    assert rows[0]["channel"] == "box_office"
    assert rows[0]["ticket_share_bp"] == 7500
    assert rows[1]["channel"] == "online"


def test_refund_rate_by_channel(db: sqlite3.Connection) -> None:
    from promptbook.box_office_reports import refund_rate_by_channel
    from promptbook.performances import get_performance
    from promptbook.ticketing import sell_tickets

    evening_id, standard_id = _on_sale(db)
    act(sell_tickets, db, evening_id, standard_id, quantity=4, sold_on="2027-02-01")
    rows = refund_rate_by_channel(db, get_performance(db, evening_id).box_production)
    assert rows[0]["channel"] == "box_office"
    assert rows[0]["sold"] == 4
    assert rows[0]["refund_bp"] == 0


def test_daily_takings(db: sqlite3.Connection) -> None:
    from promptbook.box_office_reports import daily_takings
    from promptbook.ticketing import sell_tickets

    evening_id, standard_id = _on_sale(db)
    act(sell_tickets, db, evening_id, standard_id, quantity=2, sold_on="2027-02-01")
    rows = daily_takings(db, since="2027-02-01", until="2027-02-28")
    assert rows[0]["sold_on"] == "2027-02-01"
    assert rows[0]["tickets"] == 2
    assert rows[0]["gross_cents"] == 4000


def test_waitlist_guards(db: sqlite3.Connection) -> None:
    from conftest import refuses
    from promptbook.waitlist import (
        fulfil_waitlist,
        join_waitlist,
        leave_waitlist,
        offer_next_waitlist,
    )

    evening_id, _standard_id = _on_sale(db)
    refuses(
        "buyer_email_required",
        join_waitlist,
        db,
        evening_id,
        buyer_email="  ",
        joined_on="2027-02-01",
    )
    refuses(
        "waitlist_quantity_required",
        join_waitlist,
        db,
        evening_id,
        buyer_email="a@x.io",
        joined_on="2027-02-01",
        quantity=0,
    )
    entry = act(join_waitlist, db, evening_id, buyer_email="a@x.io", joined_on="2027-02-01")
    refuses("waitlist_not_offered", fulfil_waitlist, db, entry.id)
    act(leave_waitlist, db, entry.id)
    refuses("waitlist_entry_closed", leave_waitlist, db, entry.id)
    assert act(offer_next_waitlist, db, evening_id, offered_on="2027-02-02") is None


def test_ticketing_guards(db: sqlite3.Connection) -> None:
    from conftest import raises_code, refuses
    from promptbook.ticketing import exchange_sale, group_quote, partial_refund, set_sale_status

    evening_id, standard_id = _on_sale(db)
    sale = act(sell_tickets, db, evening_id, standard_id, quantity=2, sold_on="2027-02-01")
    with raises_code("quote_quantity_required"):
        group_quote(db, standard_id, quantity=0)
    act(set_sale_status, db, sale.id, status="refunded")
    refuses("sale_not_confirmed", partial_refund, db, sale.id, quantity=1)
    refuses(
        "sale_not_confirmed",
        exchange_sale,
        db,
        sale.id,
        ticket_type_id=standard_id,
        sold_on="2027-02-02",
    )


def test_buyer_repeat_rate(db: sqlite3.Connection) -> None:
    from promptbook.box_office_reports import buyer_repeat_rate

    evening_id, standard_id = _on_sale(db)
    act(
        sell_tickets,
        db,
        evening_id,
        standard_id,
        quantity=1,
        sold_on="2027-01-10",
        buyer_email="ada@x.io",
    )
    act(
        sell_tickets,
        db,
        evening_id,
        standard_id,
        quantity=1,
        sold_on="2027-02-10",
        buyer_email="Ada@x.io",
    )
    act(
        sell_tickets,
        db,
        evening_id,
        standard_id,
        quantity=1,
        sold_on="2027-02-11",
        buyer_email="ben@x.io",
    )
    rate = buyer_repeat_rate(db, since="2027-02-01", until="2027-02-28")
    assert rate["buyers"] == 2
    assert rate["repeat_buyers"] == 1
    assert rate["repeat_rate_bp"] == 5000
