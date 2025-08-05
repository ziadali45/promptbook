"""Journal entries: balanced double-entry postings."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from promptbook.accounts import get_account
from promptbook.errors import conflict
from promptbook.family import Family, TimestampedRecord
from promptbook.period_closes import period_is_closed, period_of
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


create_entry = _ENTRIES.creator(
    _SPECS,
    defaults={"status": "draft", "reversal_of": None},
    active=False,
    dates=("entry_on",),
    required_dates=("entry_on",),
    refs=(("production_id", get_production),),
)


list_entries = _ENTRIES.lister(
    "entry_on", {"status": STATUSES}, active=False, equals=("production_id",)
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
        raise conflict("journal_line_one_sided", "a line is either a debit or a credit")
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


def _post_guard(conn: Conn, entry: JournalEntry, status: str, _extra: dict[str, Any]) -> None:
    if status == "posted" and period_is_closed(conn, period_of(entry.entry_on)):
        raise conflict("period_closed", "this ledger period is closed")
    if status == "posted" and not entry_totals(conn, entry.id)["balanced"]:
        raise conflict("journal_unbalanced", "debits must equal credits before posting")


set_entry_status = status_setter(
    "journal_entries",
    "journal_entry",
    get_entry,
    STATUSES,
    TRANSITIONS,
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


def account_balance_as_of(conn: Conn, account_id: int, *, as_of: str) -> dict[str, Any]:
    """Posted balance for one account up to a date.

    Draft entries never count: a balance that included
    unposted work would move under the reader while a
    month-end close is being prepared.
    """
    account = get_account(conn, account_id)
    day = parse_date("as_of", as_of).isoformat()
    row = conn.execute(
        """
        SELECT COALESCE(SUM(l.debit_cents), 0) AS debit_cents,
               COALESCE(SUM(l.credit_cents), 0) AS credit_cents,
               COUNT(l.id) AS lines
        FROM journal_lines l
        JOIN journal_entries e ON e.id = l.entry_id
        WHERE l.account_id = ? AND e.entry_on <= ?
          AND e.status IN ('posted', 'reversed')
        """,
        (account_id, day),
    ).fetchone()
    debit, credit = int(row[0]), int(row[1])
    return {
        "account_id": account.id,
        "account_code": account.code,
        "as_of": day,
        "debit_cents": debit,
        "credit_cents": credit,
        "balance_cents": debit - credit,
        "lines": int(row[2]),
    }


def copy_entry(
    conn: Conn,
    entry_id: int,
    *,
    actor: str,
    entry_on: str,
    memo: str = "",
    now: Stamp = None,
) -> JournalEntry:
    """Copy a journal entry and its lines as a fresh draft.

    Recurring postings such as rent start from last
    month's shape; the copy is a draft so amounts are
    reviewed before they reach the ledger.
    """
    source = get_entry(conn, entry_id)
    with mutation(conn, actor, now):
        copied = _ENTRIES.create(
            conn,
            {
                "entry_on": parse_date("entry_on", entry_on).isoformat(),
                "memo": memo or source.memo,
                "production_id": source.production_id,
                "status": "draft",
                "reversal_of": None,
                "notes": "",
            },
            actor,
            now,
        )
        for line in list_lines(conn, entry_id, limit=500).items:
            _LINES.create(
                conn,
                {
                    "entry_id": copied.id,
                    "account_id": line.account_id,
                    "debit_cents": line.debit_cents,
                    "credit_cents": line.credit_cents,
                    "notes": line.notes,
                },
                actor,
                now,
            )
    return get_entry(conn, copied.id)


def stale_draft_entries(conn: Conn, *, as_of: str, stale_days: int = 14) -> list[dict[str, Any]]:
    """Draft entries older than the stale horizon.

    A draft that old is either forgotten work or a
    posting nobody dares make; either way it should not
    sit silently in the ledger.
    """
    day = parse_date("as_of", as_of).isoformat()
    return query_dicts(
        conn,
        """
        SELECT e.id AS entry_id, e.entry_on, e.memo,
               COUNT(l.id) AS lines,
               COALESCE(SUM(l.debit_cents), 0) AS debit_cents,
               CAST(julianday(?) - julianday(e.entry_on) AS INTEGER)
                   AS age_days
        FROM journal_entries e
        LEFT JOIN journal_lines l ON l.entry_id = e.id
        WHERE e.status = 'draft'
          AND julianday(?) - julianday(e.entry_on) > ?
        GROUP BY e.id, e.entry_on, e.memo
        ORDER BY e.entry_on, e.id
        """,
        (day, day, stale_days),
    )


def unbalanced_drafts(conn: Conn) -> list[dict[str, Any]]:
    """Draft entries that cannot post yet, with the gap.

    The gap is debits minus credits in cents, signed so
    the bookkeeper knows which side is short.
    """
    rows = query_dicts(
        conn,
        """
        SELECT e.id AS entry_id, e.entry_on, e.memo,
               COUNT(l.id) AS lines,
               COALESCE(SUM(l.debit_cents), 0) AS debit_cents,
               COALESCE(SUM(l.credit_cents), 0) AS credit_cents
        FROM journal_entries e
        LEFT JOIN journal_lines l ON l.entry_id = e.id
        WHERE e.status = 'draft'
        GROUP BY e.id, e.entry_on, e.memo
        ORDER BY e.entry_on, e.id
        """,
    )
    drafts = []
    for row in rows:
        gap = int(row["debit_cents"]) - int(row["credit_cents"])
        if gap != 0 or int(row["lines"]) < 2:
            row["gap_cents"] = gap
            drafts.append(row)
    return drafts


def account_ledger(conn: Conn, account_id: int) -> list[dict[str, Any]]:
    """Posted lines for one account with a running balance.

    The running balance is debit-positive, matching the
    trial balance sign convention used elsewhere.
    """
    get_account(conn, account_id)
    rows = query_dicts(
        conn,
        """
        SELECT e.entry_on, e.id AS entry_id, e.memo,
               l.debit_cents, l.credit_cents
        FROM journal_lines l
        JOIN journal_entries e ON e.id = l.entry_id
        WHERE l.account_id = ? AND e.status IN ('posted', 'reversed')
        ORDER BY e.entry_on, e.id, l.id
        """,
        (account_id,),
    )
    balance = 0
    for row in rows:
        balance += int(row["debit_cents"]) - int(row["credit_cents"])
        row["balance_cents"] = balance
    return rows


def largest_entries(conn: Conn, *, limit: int = 10) -> list[dict[str, Any]]:
    """Largest posted journal entries by debit value."""
    if limit <= 0:
        raise conflict("limit_required", "limit must be positive")
    return query_dicts(
        conn,
        """
        SELECT e.id AS entry_id, e.entry_on, e.memo,
               COALESCE(SUM(l.debit_cents), 0) AS debit_cents,
               COUNT(l.id) AS lines
        FROM journal_entries e
        JOIN journal_lines l ON l.entry_id = e.id
        WHERE e.status IN ('posted', 'reversed')
        GROUP BY e.id, e.entry_on, e.memo
        ORDER BY debit_cents DESC, e.entry_on
        LIMIT ?
        """,
        (limit,),
    )


def search_entries(conn: Conn, *, text: str) -> list[dict[str, Any]]:
    """Journal entries whose memo contains the search text.

    LIKE wildcards in the needle are escaped, so a memo
    search for a literal percent sign stays literal.
    """
    needle = text.strip()
    if not needle:
        raise conflict("search_text_required", "search text is required")
    escaped = needle.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
    return query_dicts(
        conn,
        """
        SELECT id AS entry_id, entry_on, memo, status, production_id
        FROM journal_entries
        WHERE memo LIKE '%' || ? || '%' ESCAPE '\\'
        ORDER BY entry_on, id
        """,
        (escaped,),
    )
