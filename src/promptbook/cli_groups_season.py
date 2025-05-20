"""Season-era CLI group registrations, split from cli."""

from __future__ import annotations

from promptbook.cli_archive import BOX_LEAVES
from promptbook.cli_archive import LOAN_LEAVES as ARCHIVE_LOAN_LEAVES
from promptbook.cli_coproductions import AGREEMENT_LEAVES, SETTLEMENT_LEAVES
from promptbook.cli_effects import CHECK_LEAVES as EFFECT_CHECK_LEAVES
from promptbook.cli_effects import EFFECT_LEAVES
from promptbook.cli_legacies import PLEDGE_LEAVES, RECEIPT_LEAVES
from promptbook.cli_musicians import CALL_LEAVES as MUSICIAN_CALL_LEAVES
from promptbook.cli_musicians import ENGAGEMENT_LEAVES
from promptbook.cli_rigging import INSPECTION_LEAVES, SYSTEM_LEAVES
from promptbook.cli_specs import Leaf
from promptbook.cli_surtitles import CUE_LEAVES as SURTITLE_CUE_LEAVES
from promptbook.cli_surtitles import SCRIPT_LEAVES
from promptbook.cli_utilities import METER_LEAVES, READING_LEAVES
from promptbook.cli_volunteers import SHIFT_LEAVES as VOLUNTEER_SHIFT_LEAVES
from promptbook.cli_volunteers import VOLUNTEER_LEAVES
from promptbook.cli_wigs import FITTING_LEAVES as WIG_FITTING_LEAVES
from promptbook.cli_wigs import WIG_LEAVES

SEASON_GROUPS: tuple[tuple[str, str, tuple[Leaf, ...]], ...] = (
    ("wigs", "wig stock", WIG_LEAVES),
    ("wig-fittings", "wig fittings", WIG_FITTING_LEAVES),
    ("musician-engagements", "pit musician engagements", ENGAGEMENT_LEAVES),
    ("musician-calls", "musician calls", MUSICIAN_CALL_LEAVES),
    ("special-effects", "special effects", EFFECT_LEAVES),
    ("effect-checks", "effect safety checks", EFFECT_CHECK_LEAVES),
    ("rigging-systems", "rigging systems", SYSTEM_LEAVES),
    ("rigging-inspections", "rigging inspections", INSPECTION_LEAVES),
    ("surtitle-scripts", "surtitle scripts", SCRIPT_LEAVES),
    ("surtitle-cues", "surtitle cues", SURTITLE_CUE_LEAVES),
    ("legacy-pledges", "legacy pledges", PLEDGE_LEAVES),
    ("legacy-receipts", "legacy receipts", RECEIPT_LEAVES),
    ("coproduction-agreements", "coproduction agreements", AGREEMENT_LEAVES),
    ("coproduction-settlements", "coproduction settlements", SETTLEMENT_LEAVES),
    ("volunteers", "volunteers", VOLUNTEER_LEAVES),
    ("volunteer-shifts", "volunteer shifts", VOLUNTEER_SHIFT_LEAVES),
    ("archive-boxes", "archive boxes", BOX_LEAVES),
    ("archive-loans", "archive loans", ARCHIVE_LOAN_LEAVES),
    ("utility-meters", "utility meters", METER_LEAVES),
    ("meter-readings", "meter readings", READING_LEAVES),
)
