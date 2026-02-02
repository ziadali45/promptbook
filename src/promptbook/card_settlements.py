"""Card settlements: card takings reaching the bank.

Gross card sales, processor fees, and the net that
actually lands. Fee rate drift is invisible until the
settlements are lined up against gross.
"""

from __future__ import annotations

from dataclasses import dataclass

from promptbook.family import Family, TimestampedRecord
from promptbook.performances import get_performance

STATUSES = ("settled", "cleared", "queried")


@dataclass(frozen=True)
class CardSettlement(TimestampedRecord):
    performance_id: int
    gross_cents: int
    fees_cents: int
    net_cents: int
    settled_on: str
    reference: str
    status: str
    notes: str


_SETTLEMENTS = Family("card_settlements", CardSettlement, "card_settlement")
get_card_settlement = _SETTLEMENTS.get
list_card_settlements = _SETTLEMENTS.child_lister(
    get_performance, "performance_id", "settled_on", status_choices=STATUSES
)
