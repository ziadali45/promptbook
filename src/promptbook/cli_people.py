"""CLI leaves for people depth families."""

from __future__ import annotations

from promptbook import contracts, people_depth
from promptbook.cli_core import list_result
from promptbook.cli_core import require_conn as _conn
from promptbook.cli_register import child_leaves, id_report_leaf
from promptbook.cli_specs import NOTES, ArgSpec, Leaf, args_with

_AVAILABILITY: tuple[ArgSpec, ...] = (
    ("kind", "choice", people_depth.AVAILABILITY_KINDS),
    NOTES,
)

AVAILABILITY_LEAVES: tuple[Leaf, ...] = child_leaves(
    entity="availability",
    specs=_AVAILABILITY,
    creator=people_depth.create_availability,
    lister=people_depth.list_availability,
    getter=people_depth.get_availability,
    updater=people_depth.update_availability,
    statuses=(),
    setter=None,
    list_fields=("id", "kind", "starts_on", "ends_on"),
    add_specs=(("starts_on", "text", None), ("ends_on", "text", None)),
    add_required=("starts_on", "ends_on"),
    extra=(
        (
            "unavailable",
            "people unavailable on a date",
            lambda a, c: list_result(
                people_depth.unavailable_on(_conn(c), on=a.on),
                ("person_code", "person_name", "starts_on", "ends_on"),
            ),
            args_with((("on", "text", None),), required=("on",)),
        ),
        id_report_leaf(
            "conflicts",
            "calls inside unavailable windows",
            people_depth.availability_conflicts,
            ("call_id", "rehearsal_on", "production_code"),
        ),
    ),
)

_SKILL: tuple[ArgSpec, ...] = (
    ("skill", "text", None),
    ("level", "choice", people_depth.SKILL_LEVELS),
    NOTES,
)

SKILL_LEAVES: tuple[Leaf, ...] = child_leaves(
    entity="skill",
    specs=_SKILL,
    creator=people_depth.create_skill,
    lister=people_depth.list_skills,
    getter=people_depth.get_skill,
    updater=people_depth.update_skill,
    statuses=(),
    setter=None,
    list_fields=("id", "skill", "level"),
    add_required=("skill",),
    extra=(
        (
            "holders",
            "people holding a skill",
            lambda a, c: list_result(
                people_depth.people_with_skill(_conn(c), skill=a.skill),
                ("person_code", "person_name", "level"),
            ),
            args_with((("skill", "text", None),), required=("skill",)),
        ),
    ),
)

_CONTACT: tuple[ArgSpec, ...] = (
    ("name", "text", None),
    ("relationship", "text", None),
    ("phone", "text", None),
    ("is_primary", "flag", None),
    NOTES,
)

CONTACT_LEAVES: tuple[Leaf, ...] = child_leaves(
    entity="emergency contact",
    specs=_CONTACT,
    creator=people_depth.create_contact,
    lister=people_depth.list_contacts,
    getter=people_depth.get_contact,
    updater=people_depth.update_contact,
    statuses=(),
    setter=None,
    list_fields=("id", "name", "relationship", "phone", "is_primary"),
    add_required=("name", "phone"),
)

_TRAINING: tuple[ArgSpec, ...] = (
    ("course", "text", None),
    ("provider", "text", None),
    NOTES,
)

TRAINING_LEAVES: tuple[Leaf, ...] = child_leaves(
    entity="training record",
    specs=_TRAINING,
    creator=people_depth.create_training,
    lister=people_depth.list_training,
    getter=people_depth.get_training,
    updater=people_depth.update_training,
    statuses=(),
    setter=None,
    list_fields=("id", "course", "provider", "completed_on", "expires_on"),
    add_specs=(("completed_on", "text", None), ("expires_on", "text", None)),
    add_required=("course", "completed_on"),
    extra=(
        (
            "expiring",
            "training expiring soon",
            lambda a, c: list_result(
                people_depth.training_expiring(
                    _conn(c),
                    as_of=a.as_of,
                    within_days=a.within_days if a.within_days is not None else 60,
                ),
                ("person_code", "person_name", "course", "expires_on"),
            ),
            args_with(
                (("as_of", "text", None), ("within_days", "int", None)),
                required=("as_of",),
            ),
        ),
    ),
)

_CONTRACT: tuple[ArgSpec, ...] = (
    ("kind", "choice", contracts.KINDS),
    ("fee_cents", "text", None),
    ("payment_terms", "text", None),
    NOTES,
)

CONTRACT_LEAVES: tuple[Leaf, ...] = child_leaves(
    entity="contract",
    specs=_CONTRACT,
    creator=contracts.create_contract,
    lister=contracts.list_contracts,
    getter=contracts.get_contract,
    updater=contracts.update_contract,
    statuses=contracts.STATUSES,
    setter=contracts.set_contract_status,
    list_fields=("id", "kind", "fee_cents", "status", "starts_on", "ends_on"),
    add_specs=(
        ("production_id", "int", None),
        ("starts_on", "text", None),
        ("ends_on", "text", None),
    ),
    extra=(
        id_report_leaf(
            "production",
            "contracts for a production",
            contracts.production_contracts,
            ("contract_id", "person_name", "kind", "fee_cents", "status"),
        ),
    ),
)
