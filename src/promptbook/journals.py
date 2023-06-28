"""Journal entries: balanced double-entry postings."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from promptbook.accounts import get_account
from promptbook.errors import conflict, validation
from promptbook.family import Family, Page, TimestampedRecord
from promptbook.productions import get_production
from promptbook.store import Conn, Stamp, mutation, query_dicts
from promptbook.timeutil import parse_date
from promptbook.transitions import status_setter
from promptbook.validation import FieldSpec, clean_fields

STATUSES = ("draft", "posted", "reversed")
TRANSITIONS = {
    "draft": ("posted",),
    "posted": ("reversed",),
    "reversed": (),
}


@dataclass(frozen=True)
class JournalEntry(TimestampedRecord):
    entry_on: str
    memo: str
    production_id: int | None
    status: str
    reversal_of: int | None
    notes: str


_ENTRIES = Family("journal_entries", JournalEntry, "journal_entry")
_SPECS: dict[str, FieldSpec] = {
    "memo": ("optional_text", 300),
    "notes": ("optional_text", 500),
}

get_entry = _ENTRIES.get
update_entry = _ENTRIES.updater(_SPECS)


def create_entry(
    conn: Conn,
    *,
    actor: str,
    entry_on: str,
    production_id: int | None = None,
    now: Stamp = None,
    **values: Any,
) -> JournalEntry:
    if production_id is not None:
        get_production(conn, production_id)
    cleaned = clean_fields(values, _SPECS, partial=False)
    row = {
        **cleaned,
        "entry_on": parse_date("entry_on", entry_on).isoformat(),
        "production_id": production_id,
        "status": "draft",
        "reversal_of": None,
    }
    return _ENTRIES.create(conn, row, actor, now)


def list_entries(
    conn: Conn,
    *,
    status: str | None = None,
    production_id: int | None = None,
    limit: int = 50,
    offset: int = 0,
) -> Page[JournalEntry]:
    if status is not None and status not in STATUSES:
        raise validation("status_invalid", f"status must be one of {STATUSES}")
    return _ENTRIES.page(
        conn,
        "entry_on",
        limit,
        offset,
        equals={"status": status, "production_id": production_id},
    )


@dataclass(frozen=True)
class JournalLine(TimestampedRecord):
    entry_id: int
    account_id: int
    debit_cents: int
    credit_cents: int
    notes: str


_LINES = Family("journal_lines", JournalLine, "journal_line")
_LINE_SPECS: dict[str, FieldSpec] = {
    "debit_cents": ("money_cents", (0, 2_000_000_000, False)),
    "credit_cents": ("money_cents", (0, 2_000_000_000, False)),
    "notes": ("optional_text", 500),
}

get_line = _LINES.get
list_lines = _LINES.child_lister(get_entry, "entry_id", "id")
update_line = _LINES.updater(_LINE_SPECS)


def create_line(
    conn: Conn,
    entry_id: int,
    account_id: int,
    *,
    actor: str,
    now: Stamp = None,
    **values: Any,
) -> JournalLine:
    entry = get_entry(conn, entry_id)
    if entry.status != "draft":
        raise conflict("journal_not_draft", "only draft entries take new lines")
    account = get_account(conn, account_id)
    if not account.active:
        raise conflict("account_inactive", "an inactive account takes no lines")
    cleaned = clean_fields(values, _LINE_SPECS, partial=False)
    debit = cleaned.get("debit_cents") or 0
    credit = cleaned.get("credit_cents") or 0
    if (debit > 0) == (credit > 0):
        raise conflict(
            "journal_line_one_sided", "a line is either a debit or a credit"
        )
    row = {
        **cleaned,
        "entry_id": entry_id,
        "account_id": account_id,
        "debit_cents": debit,
        "credit_cents": credit,
    }
    return _LINES.create(conn, row, actor, now)


def entry_totals(conn: Conn, entry_id: int) -> dict[str, Any]:
    get_entry(conn, entry_id)
    row = conn.execute(
        """
        SELECT COUNT(*) AS lines,
               COALESCE(SUM(debit_cents), 0) AS debit_cents,
               COALESCE(SUM(credit_cents), 0) AS credit_cents
        FROM journal_lines WHERE entry_id = ?
        """,
        (entry_id,),
    ).fetchone()
    totals = {key: int(value) for key, value in dict(row).items()}
    totals["balanced"] = (
        totals["lines"] >= 2 and totals["debit_cents"] == totals["credit_cents"] > 0
    )
    return {"entry_id": entry_id, **totals}


def _post_guard(
    conn: Conn, entry: JournalEntry, status: str, _extra: dict[str, Any]
) -> None:
    if status == "posted" and not entry_totals(conn, entry.id)["balanced"]:
        raise conflict(
            "journal_unbalanced", "debits must equal credits before posting"
        )


set_entry_status = status_setter(
    "journal_entries", "journal_entry", get_entry, STATUSES, TRANSITIONS,
    guard=_post_guard,
)


def reverse_entry(
    conn: Conn,
    entry_id: int,
    *,
    actor: str,
    entry_on: str,
    now: Stamp = None,
) -> JournalEntry:
    """Post a mirror entry and mark the original reversed."""
    original = get_entry(conn, entry_id)
    if original.status != "posted":
        raise conflict("journal_not_posted", "only posted entries reverse")
    with mutation(conn, actor, now):
        reversal = _ENTRIES.create(
            conn,
            {
                "entry_on": parse_date("entry_on", entry_on).isoformat(),
                "memo": f"Reversal of entry {entry_id}",
                "production_id": original.production_id,
                "status": "draft",
                "reversal_of": entry_id,
                "notes": "",
            },
            actor,
            now,
        )
        for line in list_lines(conn, entry_id, limit=500).items:
            _LINES.create(
                conn,
                {
                    "entry_id": reversal.id,
                    "account_id": line.account_id,
                    "debit_cents": line.credit_cents,
                    "credit_cents": line.debit_cents,
                    "notes": "",
                },
                actor,
                now,
            )
        set_entry_status(conn, reversal.id, actor=actor, status="posted", now=now)
        set_entry_status(conn, entry_id, actor=actor, status="reversed", now=now)
    return get_entry(conn, reversal.id)


def trial_balance(conn: Conn) -> list[dict[str, Any]]:
    """Posted debit/credit totals per account, with balance.

    Reversed originals and their reversals both count as
    posted history, so they cancel in the totals instead
    of disappearing from the ledger.
    """
    return query_dicts(
        conn,
        """
        SELECT a.code AS account_code, a.name AS account_name,
               a.kind,
               COALESCE(SUM(CASE WHEN e.id IS NOT NULL
                                 THEN l.debit_cents ELSE 0 END), 0)
                   AS debit_cents,
               COALESCE(SUM(CASE WHEN e.id IS NOT NULL
                                 THEN l.credit_cents ELSE 0 END), 0)
                   AS credit_cents,
               COALESCE(SUM(CASE WHEN e.id IS NOT NULL
                                 THEN l.debit_cents - l.credit_cents
                                 ELSE 0 END), 0) AS balance_cents
        FROM accounts a
        LEFT JOIN journal_lines l ON l.account_id = a.id
        LEFT JOIN journal_entries e ON e.id = l.entry_id
          AND e.status IN ('posted', 'reversed')
        WHERE a.active = 1
        GROUP BY a.id, a.code, a.name, a.kind
        ORDER BY a.code
        """,
    )
