"""Append-only schema migrations, contiguous from 1.

Statements live in era modules (foundation, production,
people/touring, finance, audience, technical) so no single
module grows past a few hundred lines; this module only
assembles the ordered registry the store applies.
"""

from __future__ import annotations

from promptbook.migrations_archive import MIGRATION_61, MIGRATION_62
from promptbook.migrations_assets import (
    MIGRATION_39,
    MIGRATION_40,
    MIGRATION_41,
    MIGRATION_42,
    MIGRATION_43,
)
from promptbook.migrations_audience import MIGRATION_26, MIGRATION_27, MIGRATION_28
from promptbook.migrations_company import (
    MIGRATION_33,
    MIGRATION_34,
    MIGRATION_35,
    MIGRATION_36,
    MIGRATION_37,
    MIGRATION_38,
)
from promptbook.migrations_core import (
    MIGRATION_63,
    MIGRATION_64,
    MIGRATION_65,
    MIGRATION_66,
    MIGRATION_67,
    MIGRATION_68,
    MIGRATION_69,
    MIGRATION_70,
    MIGRATION_71,
    MIGRATION_72,
)
from promptbook.migrations_depth import (
    MIGRATION_44,
    MIGRATION_45,
    MIGRATION_46,
    MIGRATION_47,
    MIGRATION_48,
    MIGRATION_49,
    MIGRATION_50,
    MIGRATION_51,
    MIGRATION_52,
)
from promptbook.migrations_finance import (
    MIGRATION_19,
    MIGRATION_20,
    MIGRATION_21,
    MIGRATION_22,
    MIGRATION_23,
    MIGRATION_24,
    MIGRATION_25,
)
from promptbook.migrations_foundation import (
    MIGRATION_1,
    MIGRATION_2,
    MIGRATION_3,
    MIGRATION_4,
    MIGRATION_5,
)
from promptbook.migrations_people_touring import (
    MIGRATION_13,
    MIGRATION_14,
    MIGRATION_15,
    MIGRATION_16,
    MIGRATION_17,
    MIGRATION_18,
)
from promptbook.migrations_production import (
    MIGRATION_6,
    MIGRATION_7,
    MIGRATION_8,
    MIGRATION_9,
    MIGRATION_10,
    MIGRATION_11,
    MIGRATION_12,
)
from promptbook.migrations_season import (
    MIGRATION_53,
    MIGRATION_54,
    MIGRATION_55,
    MIGRATION_56,
    MIGRATION_57,
    MIGRATION_58,
    MIGRATION_59,
    MIGRATION_60,
)
from promptbook.migrations_technical import (
    MIGRATION_29,
    MIGRATION_30,
    MIGRATION_31,
    MIGRATION_32,
)

MIGRATIONS: tuple[tuple[int, str, tuple[str, ...]], ...] = (
    (1, "audit productions people rehearsals", MIGRATION_1),
    (2, "roles and castings", MIGRATION_2),
    (3, "venues bookings blackouts", MIGRATION_3),
    (4, "props costumes fittings", MIGRATION_4),
    (5, "performances ticketing sales", MIGRATION_5),
    (6, "rehearsal calls", MIGRATION_6),
    (7, "scenes", MIGRATION_7),
    (8, "action items", MIGRATION_8),
    (9, "budget lines", MIGRATION_9),
    (10, "milestones readiness", MIGRATION_10),
    (11, "risks decisions", MIGRATION_11),
    (12, "assignments rights", MIGRATION_12),
    (13, "availability skills", MIGRATION_13),
    (14, "emergency training", MIGRATION_14),
    (15, "contracts", MIGRATION_15),
    (16, "tours stops", MIGRATION_16),
    (17, "travel lodging", MIGRATION_17),
    (18, "per diems freight", MIGRATION_18),
    (19, "accounts", MIGRATION_19),
    (20, "journals", MIGRATION_20),
    (21, "invoices bills", MIGRATION_21),
    (22, "payments", MIGRATION_22),
    (23, "grants", MIGRATION_23),
    (24, "donors donations", MIGRATION_24),
    (25, "bank reconciliation", MIGRATION_25),
    (26, "patrons memberships group access", MIGRATION_26),
    (27, "surveys mailing lists", MIGRATION_27),
    (28, "front of house", MIGRATION_28),
    (29, "set pieces cues show reports equipment", MIGRATION_29),
    (30, "safety consumables risk assessments", MIGRATION_30),
    (31, "campaigns press assets", MIGRATION_31),
    (32, "actor roles", MIGRATION_32),
    (33, "audition sessions and auditionees", MIGRATION_33),
    (34, "payroll runs and payslip lines", MIGRATION_34),
    (35, "gift vouchers and redemptions", MIGRATION_35),
    (36, "insurance policies and claims", MIGRATION_36),
    (37, "script submissions and reader reports", MIGRATION_37),
    (38, "workshops and enrolments", MIGRATION_38),
    (39, "storage units and stored items", MIGRATION_39),
    (40, "access keys and key loans", MIGRATION_40),
    (41, "sponsors and sponsor benefits", MIGRATION_41),
    (42, "vehicles and vehicle bookings", MIGRATION_42),
    (43, "media assets and usages", MIGRATION_43),
    (44, "commissions and instalments", MIGRATION_44),
    (45, "young performer licences and chaperones", MIGRATION_45),
    (46, "seat sections and holds", MIGRATION_46),
    (47, "music works and usages", MIGRATION_47),
    (48, "purchase orders and lines", MIGRATION_48),
    (49, "board meetings and actions", MIGRATION_49),
    (50, "privacy requests and steps", MIGRATION_50),
    (51, "gala events and auction lots", MIGRATION_51),
    (52, "fixed assets and depreciation", MIGRATION_52),
    (53, "wig stock and fittings", MIGRATION_53),
    (54, "musician engagements and calls", MIGRATION_54),
    (55, "special effects and checks", MIGRATION_55),
    (56, "rigging systems and inspections", MIGRATION_56),
    (57, "surtitle scripts and cues", MIGRATION_57),
    (58, "legacy pledges and receipts", MIGRATION_58),
    (59, "coproduction agreements and settlements", MIGRATION_59),
    (60, "volunteers and shifts", MIGRATION_60),
    (61, "archive boxes and loans", MIGRATION_61),
    (62, "utility meters and readings", MIGRATION_62),
    (63, "ticket waitlist", MIGRATION_63),
    (64, "budget transfers", MIGRATION_64),
    (65, "credit notes", MIGRATION_65),
    (66, "ledger period closes", MIGRATION_66),
    (67, "house reports", MIGRATION_67),
    (68, "cast changes", MIGRATION_68),
    (69, "box office floats", MIGRATION_69),
    (70, "director notes", MIGRATION_70),
    (71, "petty cash", MIGRATION_71),
    (72, "expense claims", MIGRATION_72),
)
