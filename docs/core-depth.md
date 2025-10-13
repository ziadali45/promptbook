# Core depth: box office, budgets, and ledger control

The registers a company touches every week carry rules
beyond plain record keeping. This page describes the
behaviour that is enforced in code, not just reported.

## Ticket waitlist

A sold-out performance takes a waitlist
(`ticket_waitlist`, migration 63). Joining requires an
email and a positive quantity, and the same email cannot
hold two active entries for one performance
(`already_waitlisted`). When seats return, the box office
offers them to the longest-waiting buyer first; an offer
is then fulfilled by a sale or released when the buyer
leaves. Depth reporting counts waiting and offered
entries and the seats they want.

CLI: `tickets waitlist-join`, `waitlist-list`,
`waitlist-offer`, `waitlist-leave`.

## Budget transfers

Planned money moves between budget lines of one
production as a recorded transfer (`budget_transfers`,
migration 64), never as a silent edit. Both lines must
be live, and the source cannot give away money already
committed or spent. The transfer history shows category
to category with the reason and approver.

CLI: `budgets transfer`.

## Credit notes

A sent invoice is reduced by a credit note
(`credit_notes`, migration 65), not rewritten. The credit
cannot exceed the outstanding balance, so an invoice
never drops below what was already paid; its status
follows the new balance.

CLI: `invoices credit-note`.

## Ledger period closes

A month is closed once its draft journal entries clear
(`period_closes`, migration 66). Posting into a closed
period is refused with `period_closed`; reopening is an
explicit act for a correcting entry, and closing again
reuses the same record.

CLI: `journals close-period`, `journals reopen-period`.

## Core reports

The same registers feed read-only reports a producer
checks daily: production health signals (uncast roles,
draft budget lines, overdue invoices, unexplained
absences, performances not yet on sale), cash position
netting refund, payable, and budget claims against
box-office gross, daily takings by selling day, door
lists, waitlist depth, channel and refund mix, budget
burn rate and approval coverage, collection efficiency
and customer concentration, rehearsal cadence and
called hours, and ledger period activity with dormant
accounts and reversal chains.

CLI: `productions health`, `productions cash-position`,
`productions daily-takings`.
