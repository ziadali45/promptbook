"""CLI round trips for auditions, payroll, and vouchers."""

from __future__ import annotations

from conftest import CliRunner


def test_audition_cli_round_trip(cli: CliRunner) -> None:
    show = cli.ok(
        "productions",
        "add",
        "--code",
        "PROD-CLI",
        "--title",
        "Cli Show",
        "--opens-on",
        "2027-05-01",
        "--closes-on",
        "2027-05-20",
    )
    session = cli.ok(
        "audition-sessions",
        "add",
        "--id",
        str(show["id"]),
        "--session-on",
        "2027-04-01",
        "--starts-at",
        "10:00",
        "--ends-at",
        "12:00",
        "--capacity",
        "5",
    )
    assert session["status"] == "scheduled"
    hopeful = cli.ok(
        "auditionees",
        "add",
        "--id",
        str(session["id"]),
        "--name",
        "Sue",
        "--slot-at",
        "10:30",
    )
    cli.ok("auditionees", "status", "--id", str(hopeful["id"]), "--status", "seen")
    scored = cli.ok("auditionees", "score", "--id", str(hopeful["id"]), "--score", "77")
    assert scored["score"] == 77
    board = cli.ok("audition-sessions", "board", "--id", str(show["id"]))
    assert board["items"][0]["name"] == "Sue"


def test_payroll_cli_round_trip(cli: CliRunner) -> None:
    person = cli.ok("people", "add", "--code", "PER-CLI", "--name", "Cli Person")
    run = cli.ok(
        "payroll-runs",
        "add",
        "--code",
        "PAY-CLI",
        "--period-start",
        "2027-05-01",
        "--period-end",
        "2027-05-31",
    )
    line = cli.ok(
        "payslip-lines",
        "add",
        "--id",
        str(run["id"]),
        "--person-id",
        str(person["id"]),
        "--gross-cents",
        "2000",
        "--deductions-cents",
        "300",
    )
    assert line["net_cents"] == 170000
    totals = cli.ok("payroll-runs", "totals", "--id", str(run["id"]))
    assert totals["net_cents"] == 170000
    history = cli.ok("payroll-runs", "history", "--id", str(person["id"]))
    assert history["items"][0]["run_code"] == "PAY-CLI"


def test_voucher_cli_round_trip(cli: CliRunner) -> None:
    voucher = cli.ok(
        "gift-vouchers",
        "add",
        "--code",
        "GV-CLI",
        "--face-cents",
        "60",
        "--issued-on",
        "2027-05-01",
        "--expires-on",
        "2028-05-01",
    )
    assert voucher["balance_cents"] == 6000
    spent = cli.ok(
        "gift-vouchers",
        "redeem",
        "--id",
        str(voucher["id"]),
        "--redeemed-on",
        "2027-06-01",
        "--amount-cents",
        "25",
    )
    assert spent["amount_cents"] == 2500
    liability = cli.ok("gift-vouchers", "liability", "--as-of", "2027-06-02")
    assert liability["items"][0]["liability_cents"] == 3500


def test_insurance_cli_round_trip(cli: CliRunner) -> None:
    policy = cli.ok(
        "insurance-policies",
        "add",
        "--code",
        "INS-CLI",
        "--insurer",
        "StageCover",
        "--kind",
        "property",
        "--cover-cents",
        "50000",
        "--starts-on",
        "2027-01-01",
        "--ends-on",
        "2027-12-31",
    )
    claim = cli.ok(
        "insurance-claims",
        "add",
        "--id",
        str(policy["id"]),
        "--claimed-on",
        "2027-06-10",
        "--incident-on",
        "2027-06-01",
        "--amount-cents",
        "250",
    )
    assert claim["amount_cents"] == 25000
    settled = cli.ok(
        "insurance-claims",
        "settle",
        "--id",
        str(claim["id"]),
        "--settled-cents",
        "20000",
    )
    assert settled["status"] == "settled"
    expiring = cli.ok("insurance-policies", "expiring", "--as-of", "2027-12-01")
    assert expiring["items"][0]["code"] == "INS-CLI"


def test_literary_and_workshop_cli(cli: CliRunner) -> None:
    play = cli.ok(
        "submissions",
        "add",
        "--code",
        "SUB-CLI",
        "--title",
        "Cli Play",
        "--writer",
        "Jo",
        "--submitted-on",
        "2027-01-20",
    )
    report = cli.ok(
        "reader-reports",
        "add",
        "--id",
        str(play["id"]),
        "--reader",
        "Sam",
        "--reported-on",
        "2027-02-01",
        "--score",
        "80",
        "--recommendation",
        "develop",
    )
    assert report["score"] == 80
    board = cli.ok("submissions", "board")
    assert board["items"][0]["code"] == "SUB-CLI"
    workshop = cli.ok(
        "workshops",
        "add",
        "--code",
        "WS-CLI",
        "--title",
        "Cli Workshop",
        "--session-on",
        "2027-04-10",
        "--starts-at",
        "10:00",
        "--ends-at",
        "12:00",
        "--capacity",
        "10",
    )
    enrolment = cli.ok(
        "enrolments", "add", "--id", str(workshop["id"]), "--name", "Kim", "--places", "2"
    )
    assert enrolment["places"] == 2
    summary = cli.ok("workshops", "summary", "--since", "2027-04-01", "--until", "2027-04-30")
    assert summary["items"][0]["booked_places"] == 2


def test_storage_and_key_cli(cli: CliRunner) -> None:
    unit = cli.ok(
        "storage-units",
        "add",
        "--code",
        "STORE-CLI",
        "--name",
        "Cli Unit",
        "--capacity-items",
        "10",
    )
    item = cli.ok(
        "stored-items",
        "add",
        "--id",
        str(unit["id"]),
        "--label",
        "Flats",
        "--quantity",
        "4",
        "--stored-on",
        "2027-04-01",
    )
    assert item["status"] == "stored"
    removed = cli.ok(
        "stored-items",
        "status",
        "--id",
        str(item["id"]),
        "--status",
        "removed",
        "--removed-on",
        "2027-05-01",
    )
    assert removed["removed_on"] == "2027-05-01"
    key = cli.ok("access-keys", "add", "--code", "KEY-CLI", "--label", "Stage door")
    loan = cli.ok(
        "key-loans",
        "add",
        "--id",
        str(key["id"]),
        "--holder",
        "Sam",
        "--issued-on",
        "2027-03-01",
        "--due-on",
        "2027-03-10",
    )
    overdue = cli.ok("access-keys", "overdue", "--as-of", "2027-03-20")
    assert overdue["items"][0]["loan_id"] == loan["id"]


def test_sponsor_cli(cli: CliRunner) -> None:
    sponsor = cli.ok(
        "sponsors",
        "add",
        "--code",
        "SP-CLI",
        "--name",
        "Cli Bank",
        "--tier",
        "partner",
        "--pledged-cents",
        "5000",
    )
    assert sponsor["pledged_cents"] == 500000
    received = cli.ok("sponsors", "receive", "--id", str(sponsor["id"]), "--amount-cents", "200000")
    assert received["received_cents"] == 200000
    benefit = cli.ok(
        "sponsor-benefits",
        "add",
        "--id",
        str(sponsor["id"]),
        "--benefit",
        "Programme credit",
        "--due-on",
        "2027-03-01",
    )
    assert benefit["status"] == "promised"
    tiers = cli.ok("sponsors", "tiers")
    assert tiers["items"][0]["tier"] == "partner"


def test_vehicle_cli_round_trip(cli: CliRunner) -> None:
    van = cli.ok(
        "vehicles",
        "add",
        "--code",
        "VAN-CLI",
        "--label",
        "Cli van",
        "--seats",
        "3",
        "--insured-until",
        "2027-12-31",
    )
    assert van["kind"] == "van"
    booking = cli.ok(
        "vehicle-bookings",
        "add",
        "--id",
        str(van["id"]),
        "--starts-on",
        "2027-05-01",
        "--ends-on",
        "2027-05-02",
        "--driver",
        "Sam",
        "--odometer-start",
        "10000",
    )
    assert booking["status"] == "booked"
    cli.fails(
        1,
        "vehicle-bookings",
        "add",
        "--id",
        str(van["id"]),
        "--starts-on",
        "2027-05-02",
        "--ends-on",
        "2027-05-03",
    )
    cli.ok("vehicle-bookings", "status", "--id", str(booking["id"]), "--status", "out")
    out_rows = cli.ok("vehicles", "out", "--as-of", "2027-05-04")
    assert out_rows["items"][0]["days_overdue"] == 2
    returned = cli.ok(
        "vehicle-bookings",
        "status",
        "--id",
        str(booking["id"]),
        "--status",
        "returned",
        "--odometer-end",
        "10420",
    )
    assert returned["odometer_end"] == 10420
    usage = cli.ok("vehicles", "utilisation", "--since", "2027-05-01", "--until", "2027-05-31")
    assert usage["items"][0]["distance_km"] == 420


def test_media_cli_round_trip(cli: CliRunner) -> None:
    still = cli.ok(
        "media-assets",
        "add",
        "--code",
        "IMG-CLI",
        "--title",
        "Cli still",
        "--captured-on",
        "2027-03-01",
        "--rights-until",
        "2027-12-31",
    )
    assert still["status"] == "held"
    usage = cli.ok(
        "media-usages",
        "add",
        "--id",
        str(still["id"]),
        "--channel",
        "web",
        "--used-on",
        "2027-06-01",
    )
    assert usage["channel"] == "web"
    cli.fails(
        1,
        "media-usages",
        "add",
        "--id",
        str(still["id"]),
        "--channel",
        "poster",
        "--used-on",
        "2028-02-01",
    )
    cleared = cli.ok("media-assets", "status", "--id", str(still["id"]), "--status", "cleared")
    assert cleared["status"] == "cleared"
    expiring = cli.ok("media-assets", "rights-expiring", "--as-of", "2027-12-01")
    assert expiring["items"][0]["code"] == "IMG-CLI"
    channels = cli.ok(
        "media-assets", "usage-by-channel", "--since", "2027-06-01", "--until", "2027-06-30"
    )
    assert channels["items"][0]["channel"] == "web"


def test_search_cli_round_trip(cli: CliRunner) -> None:
    cli.ok(
        "vehicles",
        "add",
        "--code",
        "VAN-SEARCH",
        "--label",
        "Searchable van",
    )
    hits = cli.ok("search", "registers", "--term", "searchable")
    assert hits["items"][0]["register"] == "vehicle"
    summary = cli.ok("search", "summary", "--term", "VAN-SEARCH")
    by_register = {row["register"]: row["hits"] for row in summary["items"]}
    assert by_register["vehicle"] == 1
    cli.fails(2, "search", "registers", "--term", "x")
