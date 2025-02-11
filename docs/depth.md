# Commissions and young performers

## Commissioned writing

A commission briefs a writer for a fee, optionally tied
to a production, with a delivery date that cannot precede
the brief. The fee is scheduled in instalments — signing,
draft, delivery — and instalments can never schedule or
pay past the fee. Paying an instalment moves the paid
balance in the same transaction; marking one paid through
the status leaf is refused so the balance cannot drift.

```text
promptbook commissions add --code COM-NEW --title "New Play" --writer "Mina Hart" --fee-cents 1200.00
promptbook commission-instalments add --id 1 --label Signing --amount-cents 400.00 --due-on 2027-01-15
promptbook commission-instalments pay --id 1 --paid-on 2027-01-16
promptbook commissions pipeline
promptbook commission-instalments due --as-of 2027-02-01
promptbook commissions delivery-risk --as-of 2027-02-01
```

## Young performer licences

A licence records the guardian, the issued/expiry window,
and a weekly hours cap. Granting is refused until the
guardian and window are recorded. Chaperone shifts can
only be rostered under a granted licence, inside its
window, without overlap, with a chaperone who is not the
performer, and never past the weekly cap.

```text
promptbook young-performer-licences add --code LIC-1 --person-id 2 --guardian "Pat" --issued-on 2027-03-01 --expires-on 2027-05-31
promptbook young-performer-licences status --id 1 --status granted
promptbook chaperone-shifts add --id 1 --shift-on 2027-03-05 --starts-at 18:00 --ends-at 21:00 --chaperone-id 3
promptbook young-performer-licences expiring --as-of 2027-04-15
promptbook chaperone-shifts unchaperoned --as-of 2027-03-01
promptbook young-performer-licences hours --since 2027-03-01 --until 2027-03-31
```

## Seat sections and holds

Sections belong to a venue and carry a capacity; holds
reserve seats for one performance in that venue. Held and
confirmed seats together never pass section capacity, and
re-holding a released hold rechecks capacity first.

```text
promptbook seat-sections add --code SEC-STALLS --name Stalls --venue-id 1 --capacity 120
promptbook seat-holds add --id 1 --performance-id 1 --holder "School Group" --seats 30 --held-on 2027-02-01 --expires-on 2027-02-15
promptbook seat-sections availability --id 1
promptbook seat-holds expiring --as-of 2027-02-16
```

## Music royalties

A music work carries a royalty rate in basis points of
gross. Recording a usage computes the royalty once, from
the work's rate and the gross taken; invoicing a usage
with no royalty is refused.

```text
promptbook music-works add --code MUS-SCORE --title "Incidental Score" --composer "Nia Notes" --royalty-bp 500
promptbook music-usages add --id 1 --production-id 1 --used-on 2027-03-01 --gross-cents 1000.00
promptbook music-works royalties
promptbook music-usages unpaid --as-of 2027-03-15
```

## Purchase orders

Lines are added while an order is a draft and keep its
total current. Approval needs a named approver and a
non-zero total; goods receipt never passes the quantity
ordered, and the order closes itself when every line is
complete.

```text
promptbook purchase-orders add --code PO-1 --supplier "Timber Yard" --needed-on 2027-02-20
promptbook purchase-order-lines add --id 1 --description "Stage planks" --quantity 10 --unit-price-cents 15.00
promptbook purchase-orders approve --id 1 --approved-by "Sam Manager"
promptbook purchase-order-lines receive --id 1 --quantity 10
promptbook purchase-orders suppliers
promptbook purchase-orders overdue --as-of 2027-02-25
```

## Board governance

A meeting is only recorded as held when attendance met
its quorum. Actions carry an owner and due date, cannot
be due before their meeting, and need a completion date
to close.

```text
promptbook board-meetings add --code BRD-1 --title "March Board" --meeting-on 2027-03-10 --quorum-required 4
promptbook board-meetings status --id 1 --status held --attendees-count 6
promptbook board-actions add --id 1 --owner "Finance Lead" --action "Circulate budget" --due-on 2027-03-20
promptbook board-actions overdue --as-of 2027-03-25
promptbook board-actions owners
```

## Privacy subject requests

A subject request carries its received and due dates, an
owner, and an identity-verification gate: work cannot start
or finish until identity is verified. Handling steps are
owned pieces inside the request window, and fulfilment is
refused while any step is open or blocked. Refusal needs a
recorded reason.

```text
promptbook privacy-requests add --code PRIV-1 --subject-name "Pat Patron" --kind access --received-on 2027-03-01 --due-on 2027-03-31
promptbook privacy-request-steps add --id 1 --label "Export patron record" --due-on 2027-03-15
promptbook privacy-requests status --id 1 --status in_progress --identity-verified yes
promptbook privacy-request-steps status --id 1 --status done --completed-on 2027-03-18
promptbook privacy-requests status --id 1 --status fulfilled --completed-on 2027-03-20
promptbook privacy-requests overdue --as-of 2027-04-05
promptbook privacy-requests workload
promptbook privacy-request-steps due --as-of 2027-03-20
```

## Gala auctions

A gala event carries a fundraising target; donor lots are
pledged, offered, and sold only while the gala is open. A
sale needs a named winner and a bid at or above reserve,
and the winning bid moves the event total in the same
transaction. Closing is refused while lots are still
offered, and a gala with sales cannot be cancelled.

```text
promptbook gala-events add --code GALA-1 --title "Spring Gala" --event-on 2027-04-15 --target-cents 1000.00
promptbook auction-lots add --id 1 --donor "Poster Donor" --title "Signed poster" --reserve-cents 500.00
promptbook gala-events status --id 1 --status open
promptbook auction-lots status --id 1 --status offered
promptbook auction-lots sell --id 1 --winner "Bidder One" --winning-bid-cents 75000
promptbook gala-events progress
promptbook auction-lots donors
```

## Fixed assets

A fixed asset carries purchase cost, residual value, and
useful life. Depreciation entries move accumulated value
atomically, never below residual, and one posted entry per
period is allowed. Reversing an entry gives the amount
back; disposal needs a date on or after acquisition.

```text
promptbook fixed-assets add --code FA-DESK --name "Lighting desk" --category lighting --acquired-on 2026-01-15 --cost-cents 1200.00 --residual-cents 200.00
promptbook depreciation-entries add --id 1 --period-on 2026-01-31 --amount-cents 100.00
promptbook fixed-assets register
promptbook fixed-assets due --as-of 2026-03-01
promptbook depreciation-entries reverse --id 1
```

## Depth analytics

Cross-register analytics expose fixed-asset book value by
production, depreciation by method, privacy ageing by kind,
gala donor concentration, commission exposure by writer,
and seat-hold conversion by section.

```text
promptbook analytics asset-book
promptbook analytics depreciation-methods --since 2026-01-01 --until 2026-02-28
promptbook analytics privacy-ageing --as-of 2027-04-05
promptbook analytics gala-donors
promptbook analytics commission-exposure --as-of 2027-03-10
promptbook analytics seat-hold-conversion
```
