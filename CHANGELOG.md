# Changelog

All notable changes to Promptbook are recorded here. The
format follows Keep a Changelog and versions follow
semantic versioning.

## [Unreleased]

## [1.0.1] - 2024-01-10

### Fixed

- CI coverage artifact assertion now matches the
  published `coverage-reports` artifact name; final
  depth guard-refusal tests cover the validation
  branches of the last registers.

## [1.0.0] - 2023-12-29

### Added

- README usage, environment, deployment, and API
  contract sections; final-depth lister tests.

### Fixed

- Ruff formatting and import order across the final
  depth modules; strict mypy creator return type and
  budget concentration typing.

## [0.72.0] - 2023-12-02

### Added

- Finance cash counts (migration 111), ticket seat
  upgrades (migration 112), and rehearsal warmups
  (migration 113), plus CLI leaves, a final-depth
  guide, and CLI round-trip tests.

## [0.71.0] - 2023-11-14

### Added

- Production photo calls (migration 108), box office
  discrepancies (migration 109), and performance
  recording consents (migration 110), plus CLI leaves.
  Final-depth CLI leaves and migrations 90+ split into
  their own modules.

## [0.70.0] - 2023-10-30

### Added

- Performance latecomer holds (migration 105),
  invoice payment plans (migration 106) with
  instalment collection, and rehearsal room setups
  (migration 107) with layout labour totals, plus CLI
  leaves for all three.

## [0.69.0] - 2023-10-14

### Added

- Bill approvals (migration 102) with segregation of
  duties, production budget reviews (migration 103)
  with variance flagging, and ticket comp approvals
  (migration 104) capped at a tenth of capacity, plus
  CLI leaves for all three.

## [0.68.0] - 2023-10-09

### Added

- Grant claims (migration 99) with evidence and
  overdraw guards, rehearsal scene timings
  (migration 100) with overrun summary, and performance
  crew calls (migration 101) with arrival counts, plus
  CLI leaves for all three.

## [0.67.0] - 2023-09-22

### Added

- Box office shifts (migration 96) with variance
  disputes, production load-ins (migration 97) with
  arrival flow, and ticket price changes (migration 98)
  applied and reverted atomically, plus CLI leaves.

## [0.66.0] - 2023-09-12

### Added

- Royalty statements (migration 93) with issue/pay
  guards, invoice reminders (migration 94) with amount
  snapshots and bounce summary, and rehearsal late
  arrivals (migration 95) with excused totals, plus CLI
  leaves for all three.

## [0.65.0] - 2023-09-02

### Added

- Understudy swaps (migration 90) with announced-cover
  summary, ticket refund requests (migration 91) with
  approval, payment, and liability summary, and rehearsal
  fight calls (migration 92) with weapons-check guard,
  plus CLI leaves for all three.

## [0.64.1] - 2023-08-20

### Changed

- Grade-90 fixes: split the core-depth CLI leaf table
  into show-day and front-of-house tables under 500
  lines each, publish per-module coverage JSON from CI,
  and name the exact security pinning tests.

## [0.64.0] - 2023-08-08

### Added

- Headset loans (migration 88) for access equipment
  with deposit summary, and first aid incidents
  (migration 89) with severity summary, plus CLI
  leaves for both.

## [0.63.0] - 2023-07-24

### Added

- Follow spot assignments (migration 86) with coverage
  summary, and stage door sign-ins (migration 87) with
  in-building summary, plus CLI leaves for both.

## [0.62.0] - 2023-07-11

### Added

- Dressing room assignments (migration 84) with room
  summary, and guest list entries (migration 85) with
  arrival and no-show summary, plus CLI leaves for both.

## [0.61.0] - 2023-06-25

### Added

- Cloakroom tickets (migration 82) with claim and
  unclaimed summary, and quick changes (migration 83)
  with tight-change summary, plus CLI leaves for both.

## [0.60.0] - 2023-06-10

### Added

- Interval orders (migration 80) with unclaimed-waste
  summary, and ticket exchanges (migration 81) moving a
  confirmed sale to another performance with fee summary,
  plus CLI leaves for both.

## [0.59.0] - 2023-05-29

### Added

- Script versions (migration 78) superseding prior
  drafts with a page-movement summary, and design
  approvals (migration 79) with missing-area summary,
  plus CLI leaves for both.

## [0.58.0] - 2023-05-13

### Added

- Costume laundry (migration 76) with turnaround
  summary and prop repairs (migration 77) with repair
  summary, plus CLI leaves for both.

## [0.57.0] - 2023-05-06

### Added

- Bank deposits (migration 74) with unbanked-cash
  summary and card settlements (migration 75) with
  fee summary, plus CLI leaves for both.

### Changed

- More table allowlists omit timestamp columns where
  the assembler restores them.

## [0.56.0] - 2023-04-25

### Added

- Programme prints register (migration 73): print runs
  per performance, waste summary, and CLI leaves.

## [0.55.0] - 2023-04-16

### Added

- Expense claims register (migration 72): submission,
  approve/reject/pay decisions, queue and category
  summaries, and CLI leaves.

### Changed

- Table allowlists omit timestamp columns where the
  assembler restores them; more CLI report leaves are
  table-driven.

## [0.54.0] - 2023-04-03

### Added

- Petty cash register (migration 71): recorded spends
  with category and receipt reference, receipt-coverage
  summary, and CLI leaves.

### Changed

- Funding CLI report leaves are table-driven.

## [0.53.0] - 2023-03-22

### Added

- Director notes register (migration 70): rehearsal
  notes with priority and person, addressed/dropped
  closure, open-notes summary, and CLI leaves.

## [0.52.0] - 2023-03-04

### Added

- Box office floats register (migration 69): drawer
  counts with money parsing, variance summary, and
  CLI leaves.

## [0.51.0] - 2023-02-14

### Added

- Cast changes register (migration 68): announcing a
  cover going on, settling played or withdrawn, cover
  appearances summary, and CLI leaves.

### Changed

- More analytics and ticketing CLI leaves are
  table-driven.

## [0.50.0] - 2023-02-06

### Added

- House reports register (migration 67): filing with
  capacity and delay guards, amendments, curtain-delay
  summary, missing-report gap list, house fill by venue,
  and CLI leaves.

### Changed

- Analytics CLI leaves are table-driven via a shared
  report-leaves builder.

## [0.49.0] - 2023-01-21

### Added

- Pattern report CLI leaves and production margin
  ranking across the season.

## [0.48.0] - 2024-12-30

### Added

- Invoice size bands, budget category concentration,
  rehearsal call-time pattern, and ledger posting
  weekday pattern reports.

## [0.47.0] - 2024-12-11

### Added

- Buyer repeat-rate report for the box office.

## [0.46.0] - 2024-11-25

### Added

- Matinee/evening split report for productions.

### Fixed

- Company size and production health counted castings
  as `confirmed`; the register status is `accepted`.

## [0.45.1] - 2024-11-18

### Added

- Doctor diagnostics command and troubleshooting guide;
  CI publishes a coverage artifact.

### Fixed

- Grade-80 findings: env example secret guard test,
  branch coverage restored to the 97% gate with guard
  refusal tests across core and depth registers, and
  duplication back under the 20% ceiling via shared
  test fixtures.

## [0.45.0] - 2024-11-05

### Added

- Account kind totals and rehearsal cadence reports;
  core report CLI leaves for production health, cash
  position, and daily takings.

### Changed

- Rehearsal planning tests use the shared show fixture.

## [0.44.0] - 2024-10-28

### Added

- Production health signals and daily takings reports.

## [0.43.0] - 2024-10-10

### Added

- Production cash position report netting refund,
  payable, and budget claims against gross.

### Changed

- Shared weekday names and basis-point shares; core
  production tests use a shared show fixture.

## [0.42.0] - 2024-09-28

### Added

- Weekday sales and called-hours reports.

### Changed

- Sales by type moved beside the box-office reports;
  ticketing re-exports it.

## [0.41.0] - 2024-09-09

### Added

- Refund rate by channel and budget approval coverage
  reports.

### Changed

- Box-office summary moved beside the box-office
  reports; ticketing re-exports it.

## [0.40.0] - 2024-08-24

### Added

- Dormant accounts report.

### Changed

- Largest entries and memo search moved beside the
  ledger reports; journals re-exports them.

## [0.39.0] - 2024-08-12

### Added

- Due-next-days cash view for receivables and payables.

### Changed

- Invoice and bill ageing buckets moved beside the
  receivables reports; invoices re-exports them.

## [0.38.0] - 2024-07-19

### Added

- Run length distribution report.

### Changed

- Playwright summary and overlapping productions moved
  beside the production reports; productions re-exports
  them.

## [0.37.0] - 2024-07-05

### Added

- Rehearsal rest-day pattern report.

### Changed

- Absence follow-ups and focus summary moved to a
  rehearsal reports module; rehearsals re-exports them.

## [0.36.0] - 2024-06-21

### Added

- Sellout performances, customer concentration, and
  curtain pattern reports.

### Changed

- Category forecast moved beside the budget reports;
  budgets re-exports it.

## [0.35.0] - 2024-06-11

### Added

- Company size and journal reversal chain reports.

### Changed

- Draft budget queue moved beside the budget reports;
  budgets re-exports it.

## [0.34.0] - 2024-05-27

### Added

- Channel mix by production and rehearsal attendance
  rate reports.

### Changed

- Contingency status moved beside the budget reports;
  budgets re-exports it.

## [0.33.0] - 2024-05-11

### Added

- Person call-conflict report and journal entries by
  month, with draft backlog per month.

### Changed

- Forecast at completion moved beside the budget
  reports; budgets re-exports it.

## [0.32.0] - 2024-04-29

### Added

- Payment lag by customer and advance sales curve
  reports.

### Changed

- Category share and box-office yield moved beside
  their report modules; originals re-export them.

## [0.31.0] - 2024-04-14

### Added

- Budget burn rate against run progress and season
  load by month.
- Core-depth documentation for the waitlist, budget
  transfers, credit notes, and period closes.

### Changed

- Overspend report moved beside the budget reports;
  budgets re-exports it.

## [0.30.0] - 2024-03-25

### Added

- Collection efficiency report and occupancy by
  performance report.

### Changed

- Run bookends and venue day sheet moved beside the
  performance reports; performances re-exports them.

## [0.29.0] - 2024-03-12

### Added

- Waitlist depth and fulfilment, front-of-house door
  list, rehearsal room utilisation, and budget
  transfer history.

### Changed

- Buyer history, refund queue, and comp-limit reports
  moved beside the box-office reports; double-day and
  dark-day reports beside the performance reports.
  Original modules re-export them.

## [0.28.0] - 2024-02-25

### Added

- CLI leaves for the core-depth registers: waitlist
  join/list/offer/leave, budget transfer, credit note,
  and ledger period close/reopen.

### Changed

- Top-buyers and sales-velocity reports moved beside
  the box-office reports; ticketing re-exports them.

## [0.27.0] - 2024-02-14

### Added

- Ticket waitlist (migration 63): join with duplicate
  guard, offer the longest-waiting buyer, leave.
- Budget transfers (migration 64): move planned money
  between live lines of one production, capped at the
  uncommitted plan, with an audit record.
- Credit notes (migration 65): reduce a sent invoice
  without rewriting it, status following the balance.
- Ledger period closes (migration 66): close a month
  once its drafts clear, reopen for corrections, and
  refuse posting into a closed period.

## [0.26.0] - 2024-01-29

### Added

- Core depth: revival candidates and openings by week;
  dark days and run bookends; sales velocity and top
  buyers; absence follow-ups and focus summaries;
  draft-line queues and category forecasts; invoice
  and bill ageing buckets; largest entries and memo
  search; advance-versus-door split and refund
  liability for cancelled performances.

### Changed

- Action-ageing and casting-coverage reports moved
  beside productions; settlement tests share one
  sold-show fixture; the duplication gate now treats
  a final DDL column line as schema boilerplate.

## [0.25.0] - 2024-01-15

### Added

- Core depth: overlapping runs and close blockers;
  venue turnarounds and double-performance days; ticket
  exchanges and complimentary-ticket limits; rehearsal
  duplication and per-person weekly load; whole-budget
  approval and contingency status; duplicate-invoice
  candidates and oldest-first payment allocation;
  unbalanced drafts and running-balance ledgers;
  weekly gross and per-performance settlement.

### Changed

- Capacity, refund-rate, ticket-mix, milestone, risk,
  and scene reports moved beside the core registers.

## [0.24.0] - 2024-01-01

### Added

- Core depth: production timelines and playwright
  summaries; performance cloning and capacity resizing
  above seats sold; partial ticket refunds and group
  price quotes; rehearsal streaks and dark stretches;
  budget commitments capped at plan and actual-spend
  recording; supplier statements and overdue chase
  steps; journal copying, stale drafts, and account
  balances; royalty accrual and break-even seats.

### Changed

- Attendance, receivables, payables, journal activity,
  grant, donation, and period-comparison reports moved
  beside the registers they summarise.

## [0.23.0] - 2023-12-05

### Added

- Core depth: production run windows, revivals, and
  closing-soon reports; performance timing, day sheets,
  and rescheduling with clash guards; box-office yield,
  buyer history, and refund queues; rehearsal load and
  room-clash reports; budget overspend, category share,
  and forecast at completion; customer statements,
  account balances as of a date, and production gross.

### Changed

- Production, performance, budget, receivables, call,
  and box-office reports split into report modules
  beside the registers they summarise.

## [0.22.1] - 2023-11-22

### Changed

- Lint now enforces a cyclomatic complexity ceiling
  (C901, max 14) alongside the existing rule sets.

## [0.22.0] - 2023-11-06

### Added

- Utility meters and readings: usage is derived from the
  previous reading, rollbacks are refused, and disputed
  readings block meter retirement.
- Archive analytics for utility cost per venue.

## [0.21.0] - 2023-10-27

### Added

- Production archive boxes and research loans: sealing
  needs counted contents, disposal waits for open loans,
  and returns stamp their date.
- Season analytics for archive coverage per production.

## [0.20.0] - 2023-10-18

### Added

- Co-production agreements and settlements: the partner
  share is computed from gross and moves recoupment.
- Volunteers and shifts: only active volunteers are
  scheduled and worked shifts record minutes.
- Season analytics for coproduction recoupment and
  volunteer hours.

### Changed

- Production table allowlists and coverage analytics
  leaves split into depth modules.

## [0.19.0] - 2023-10-09

### Added

- Surtitle scripts and cues: readiness recounts live
  cues and refuses an empty script.
- Legacy pledges and receipts: receipts move the pledge
  total and cannot pass the estimate unrevised.
- Season analytics for surtitle coverage and the legacy
  pipeline.

### Changed

- Finance, people, and touring table allowlists moved
  into the depth allowlist module.

## [0.18.0] - 2023-09-22

### Added

- Special effects and safety checks: firing requires
  approval, an unexpired licence, and a passed check.
- Rigging systems and inspections: completing an
  inspection moves system dates and service status.
- Season analytics for effect risk and rigging due.

### Changed

- Audience and technical table allowlists and
  operations analytics leaves split into depth modules.

## [0.17.0] - 2023-09-08

### Added

- Wig stock and fittings: fittings complete only while
  the wig is wearable, and retiring a wig with scheduled
  fittings is refused.
- Pit musician engagements and calls: confirmation
  refuses double-booking, and settling a played call
  moves its fee into the engagement paid total.
- Season analytics for wig readiness and musician fee
  exposure by production.

### Changed

- Depth table allowlists and company/depth analytics
  leaves split into their own modules.

## [0.16.1] - 2023-08-24

### Fixed

- Migration checksums are recorded and verified on open;
  a tampered recorded migration is refused.
- SQL lint exemption is narrowed to the allowlisted
  identifier modules instead of the whole repository.
- CLI registry, schema allowlist, literal search
  wildcards, and migration era coverage are pinned by
  tests; security evidence and onboarding smoke checks
  are documented and run in CI.

## [0.16.0] - 2023-08-16

### Added

- Depth analytics for fixed-asset book value, depreciation
  methods, privacy ageing, gala donor concentration,
  commission exposure, and seat-hold conversion.

### Changed

- Analytics reports name windows and rows per report across
  inventory, funding, audience, box-office, and workforce.

## [0.15.0] - 2023-08-07

### Added

- Fixed assets and depreciation entries: entries move
  accumulated value atomically, never below residual,
  one posted entry per period, reversal gives the amount
  back, with register and depreciation-due reports.

### Changed

- Creator seam now carries row guards, parent guards,
  unique scopes, and parent-field creation; production,
  grant, invoice, bill, donation, media, press, lost
  property, sponsor, vehicle, role, scene, ticket-type,
  set-piece, and blackout creators share it.

## [0.14.0] - 2023-07-20

### Added

- Privacy subject requests and handling steps: identity
  verification gates work and fulfilment, steps stay inside
  the request window, refusal needs a reason, with overdue,
  workload, and steps-due reports.
- Gala events and auction lots: lots sell only while the
  gala is open, at or above reserve to a named winner, and
  the winning bid moves the event total atomically, with
  progress and donor reports.

### Changed

- Creator seam now carries dates, references, defaults, and
  date windows; commission, licence, seat-section, purchase
  order, and board-meeting creators share it, and analytics
  reports name their windows per report.

## [0.13.0] - 2023-07-09

### Added

- Purchase orders and lines: draft lines keep the total
  current, approval needs a named approver, receipt
  never passes quantity ordered, with supplier spend
  and overdue reports.
- Board meetings and actions: held needs quorum,
  actions carry owner and due date, with overdue,
  owner, and attendance reports.

## [0.12.0] - 2023-06-28

### Added

- Seat sections and holds: held plus confirmed seats
  never pass section capacity for a performance, with
  availability and expiring-hold reports.
- Music works and royalty usages: royalty computed from
  basis points of gross at record time, with production
  totals and unpaid-royalty reports.

### Changed

- As-of and window day helpers moved to `timeutil`;
  analytics and domain reports share them instead of
  re-parsing dates per report.

## [0.11.0] - 2023-06-15

### Added

- Commissions and fee instalments: instalments can never
  schedule or pay past the fee, paying moves the balance
  atomically, with pipeline, due, and delivery-risk
  reports.
- Young performer licences and chaperone shifts: grant
  needs guardian and window, shifts roster only inside a
  granted licence under its weekly hours cap, with
  expiring, unchaperoned, and hours reports.

### Changed

- Action leaves (score, decide, redeem, settle, receive,
  match, reverse) share one seam; voucher/insurance
  leaves split into `cli_cover` and vehicle leaves into
  `cli_fleet`, all with same-commit deletions.

## [0.10.1] - 2023-06-08

### Changed

- Grade-50 review fixes: migration upgrade-path test,
  transfer and actor-role CLI refusal tests, search/media/
  vehicle rows in the security threat model, and container
  and devcontainer setup documented in the README.

## [0.10.0] - 2023-05-23

### Added

- Company vehicles and bookings with double-booking and
  lapsed insurance/inspection guards, odometer-checked
  returns, utilisation, and cover-expiring reports.
- Media assets and usages with rights-window guards:
  use after rights lapse or of a retired asset is refused.
- Cross-register search over productions, people, venues,
  sponsors, vehicles, and media assets, with hit summary.
- Vehicle fleet and media rights-risk analytics.

### Changed

- Planning, patron, workforce, and funding analytics split
  from their parent modules; asset-era migrations split
  from company migrations, all with same-commit deletions.

## [0.9.0] - 2023-05-08

### Added

- Storage units and stored items with capacity guards and
  dated removals, access keys and key loans with copies-out
  and overdue reporting, and sponsors with pledge receipts
  and promised-benefit delivery tracking.
- Company-operations analytics: audition funnel, payroll
  trend, voucher breakage, insurance exposure, literary
  pipeline, workshop fill, storage pressure, key risk, and
  sponsor pipeline, each with a CLI report leaf.
- Company operations guide covering every new family.

### Changed

- Operations CLI leaves split at the asset seam (storage,
  keys, sponsors) and funding analytics split out of finance
  analytics, with same-commit deletions.

## [0.8.0] - 2023-04-27

### Added

- Auditions: sessions with capacity and slot guards,
  auditionees, scores, casting decisions, and a decision
  board per production.
- Payroll runs and payslip lines with derived net pay, an
  empty-run approval guard, run totals, and pay history.
- Gift vouchers with balance-drawn redemptions, expiry
  guards, and outstanding liability reporting.
- Insurance policies and claims bounded by cover windows,
  script submissions with reader reports, and education
  workshops with capacity-guarded enrolments.

### Changed

- CLI register, finance, and sales-analytics modules split
  at real seams (report leaves, funding leaves, box-office
  analytics) with same-commit deletions; child leaves now
  default to no status flow instead of repeating it.

## [0.7.0] - 2023-04-12

### Added

- Cross-production analytics: box office, production
  health, finance, audience, people, touring, inventory,
  marketing, and operations reports with basis-point
  shares, forecasts, a company dashboard, and ageing
  buckets, exposed through `promptbook analytics`.
- CycloneDX SBOM generated from the committed lockfile in
  CI and release workflows.

### Changed

- Migrations split into era modules and bank lines,
  equipment, consumables, mailing, merchandise, and press
  split out of their parent modules, each under the size
  cap with same-commit deletions.
- CLI numeric flags no longer silently default an explicit
  zero; invalid values reach domain validation and are
  refused with a stable error code.

## [0.6.0] - 2023-04-03

### Added

- Import/export for allowlisted tables in JSON and CSV,
  with per-row savepoints and an indexed error report.
- Checksummed backup bundles, verified restore, and
  audit trail queries.
- Actor roles with explicit grants, self-grant refusal,
  and segregation-of-duties checks.

## [0.5.0] - 2023-03-17

### Added

- Bank reconciliation: accounts, statements, signed lines
  matched to payments, donations, and grants to the cent;
  statements close only when fully explained.
- Audience: patrons with per-channel consent, memberships,
  group and access bookings bounded by house capacity,
  surveys, mailing lists, and subscriptions.
- Front of house: usher shifts, house incidents, lost
  property with named claimants, merchandise stock.
- Technical: set pieces, cues unique per kind, show
  reports, equipment safety checks, consumables, and
  risk assessments.
- Marketing: campaigns with budget-bounded channel spend,
  press invitations and quotes, approved assets.

## [0.4.0] - 2023-03-08

### Added

- Donations with donor and campaign totals; refunded gifts
  leave the totals.
- Cashflow forecast by due week and production profit and
  loss report.

## [0.3.0] - 2023-02-20

### Added

- Rehearsal depth: calls with attendance and double-booking
  guards, scenes with running-order breakdown, action items
  with overdue reporting.
- Production depth: budget lines with variance, milestones,
  readiness sign-off, risks, decision log, creative
  assignments, rights licences with royalty-due reporting.
- People depth: availability windows, skills, emergency
  contacts, training expiry, contracts.
- Touring: tours and stops with settlement, travel legs,
  accommodation, per diems, freight, tour costs report.
- Finance foundations: chart of accounts, balanced journals
  with reversal and trial balance, invoices, bills,
  payments, aged debtors and creditors, grants with
  restricted funding, donors.
- Guides for rehearsals, production depth, people depth,
  touring, and finance.

### Changed

- Shared seams for status setters, child-family creation,
  and CLI leaf registration; command groups are table-driven.

## [0.2.0] - 2023-02-06

### Added

- Casting: roles with billing order, offers, acceptance
  conflict rules, covers, casting board, uncast roles.
- Venues: register with capacity and stage dimensions,
  bookings with overlap and blackout guards, utilisation.
- Props and costumes: registers, assignments with
  availability guards, fittings, cleaning queue, plots.
- Performances and ticketing: scheduling with capacity
  snapshot, ticket types, box-office sales in exact USD
  cents with capacity and allocation guards.
- Healthcheck command with `health` alias, version and
  metrics commands, structured logging, opt-in error
  tracking, Prometheus counters.
- Container image, devcontainer, CI and release
  workflows, duplication and editorconfig gates.

### Changed

- Status transitions, grouped reporting, inventory, and
  CLI register leaves moved behind shared seams.
- Mutations are atomic under `BEGIN IMMEDIATE` with
  savepoint nesting; the database file is owner-only.

## [0.1.0] - 2023-01-27

### Added

- Productions, people, and rehearsal scheduling over a
  SQLite store with migrations and an audit log.
