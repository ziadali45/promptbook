"""Schema migrations 6-12: rehearsal and production depth."""

from __future__ import annotations

MIGRATION_6 = (
    """
    CREATE TABLE rehearsal_calls (
        id INTEGER PRIMARY KEY,
        rehearsal_id INTEGER NOT NULL
            REFERENCES rehearsals (id),
        person_id INTEGER NOT NULL REFERENCES people (id),
        role_id INTEGER REFERENCES roles (id),
        call_time TEXT,
        status TEXT NOT NULL DEFAULT 'called',
        arrived_at TEXT,
        absence_reason TEXT NOT NULL DEFAULT '',
        notes TEXT NOT NULL DEFAULT '',
        created_at TEXT NOT NULL, updated_at TEXT NOT NULL,
        UNIQUE (rehearsal_id, person_id)
    )
    """,
    "CREATE INDEX call_rehearsal_idx ON rehearsal_calls (rehearsal_id, status)",
    "CREATE INDEX call_person_idx ON rehearsal_calls (person_id, status)",
)

MIGRATION_7 = (
    """
    CREATE TABLE scenes (
        id INTEGER PRIMARY KEY,
        production_id INTEGER NOT NULL
            REFERENCES productions (id),
        act_number INTEGER NOT NULL DEFAULT 1,
        scene_number INTEGER NOT NULL DEFAULT 1,
        title TEXT NOT NULL DEFAULT '',
        location TEXT NOT NULL DEFAULT '',
        estimated_minutes INTEGER,
        status TEXT NOT NULL DEFAULT 'planned',
        notes TEXT NOT NULL DEFAULT '',
        created_at TEXT NOT NULL, updated_at TEXT NOT NULL,
        UNIQUE (production_id, act_number, scene_number)
    )
    """,
    "CREATE INDEX scene_idx ON scenes (production_id, act_number, scene_number)",
)

MIGRATION_8 = (
    """
    CREATE TABLE action_items (
        id INTEGER PRIMARY KEY,
        production_id INTEGER NOT NULL
            REFERENCES productions (id),
        rehearsal_id INTEGER REFERENCES rehearsals (id),
        owner_id INTEGER REFERENCES people (id),
        title TEXT NOT NULL,
        category TEXT NOT NULL DEFAULT 'general',
        priority TEXT NOT NULL DEFAULT 'normal',
        status TEXT NOT NULL DEFAULT 'open',
        due_on TEXT, completed_on TEXT,
        notes TEXT NOT NULL DEFAULT '',
        created_at TEXT NOT NULL, updated_at TEXT NOT NULL
    )
    """,
    "CREATE INDEX action_idx ON action_items (production_id, status, due_on)",
    "CREATE INDEX action_owner_idx ON action_items (owner_id, status)",
)

MIGRATION_9 = (
    """
    CREATE TABLE budget_lines (
        id INTEGER PRIMARY KEY,
        production_id INTEGER NOT NULL
            REFERENCES productions (id),
        category TEXT NOT NULL,
        description TEXT NOT NULL DEFAULT '',
        planned_cents INTEGER NOT NULL DEFAULT 0,
        committed_cents INTEGER NOT NULL DEFAULT 0,
        actual_cents INTEGER NOT NULL DEFAULT 0,
        status TEXT NOT NULL DEFAULT 'draft',
        approved_by TEXT NOT NULL DEFAULT '',
        notes TEXT NOT NULL DEFAULT '',
        created_at TEXT NOT NULL, updated_at TEXT NOT NULL
    )
    """,
    "CREATE INDEX budget_idx ON budget_lines (production_id, category)",
)

MIGRATION_10 = (
    """
    CREATE TABLE milestones (
        id INTEGER PRIMARY KEY,
        production_id INTEGER NOT NULL
            REFERENCES productions (id),
        name TEXT NOT NULL,
        due_on TEXT NOT NULL,
        status TEXT NOT NULL DEFAULT 'pending',
        completed_on TEXT,
        owner_id INTEGER REFERENCES people (id),
        notes TEXT NOT NULL DEFAULT '',
        created_at TEXT NOT NULL, updated_at TEXT NOT NULL
    )
    """,
    """
    CREATE TABLE readiness_items (
        id INTEGER PRIMARY KEY,
        production_id INTEGER NOT NULL
            REFERENCES productions (id),
        area TEXT NOT NULL,
        item TEXT NOT NULL,
        status TEXT NOT NULL DEFAULT 'pending',
        checked_by TEXT NOT NULL DEFAULT '',
        checked_on TEXT,
        notes TEXT NOT NULL DEFAULT '',
        created_at TEXT NOT NULL, updated_at TEXT NOT NULL
    )
    """,
    "CREATE INDEX milestone_idx ON milestones (production_id, due_on)",
    "CREATE INDEX readiness_idx ON readiness_items (production_id, area)",
)

MIGRATION_11 = (
    """
    CREATE TABLE risks (
        id INTEGER PRIMARY KEY,
        production_id INTEGER NOT NULL
            REFERENCES productions (id),
        title TEXT NOT NULL,
        likelihood INTEGER NOT NULL DEFAULT 3,
        impact INTEGER NOT NULL DEFAULT 3,
        status TEXT NOT NULL DEFAULT 'open',
        mitigation TEXT NOT NULL DEFAULT '',
        owner_id INTEGER REFERENCES people (id),
        notes TEXT NOT NULL DEFAULT '',
        created_at TEXT NOT NULL, updated_at TEXT NOT NULL
    )
    """,
    """
    CREATE TABLE decisions (
        id INTEGER PRIMARY KEY,
        production_id INTEGER NOT NULL
            REFERENCES productions (id),
        decided_on TEXT NOT NULL,
        decision TEXT NOT NULL,
        decided_by TEXT NOT NULL,
        rationale TEXT NOT NULL DEFAULT '',
        notes TEXT NOT NULL DEFAULT '',
        created_at TEXT NOT NULL, updated_at TEXT NOT NULL
    )
    """,
    "CREATE INDEX risk_idx ON risks (production_id, status)",
    "CREATE INDEX decision_idx ON decisions (production_id, decided_on)",
)

MIGRATION_12 = (
    """
    CREATE TABLE production_assignments (
        id INTEGER PRIMARY KEY,
        production_id INTEGER NOT NULL
            REFERENCES productions (id),
        person_id INTEGER NOT NULL REFERENCES people (id),
        responsibility TEXT NOT NULL,
        fee_cents INTEGER,
        status TEXT NOT NULL DEFAULT 'engaged',
        starts_on TEXT, ends_on TEXT,
        notes TEXT NOT NULL DEFAULT '',
        created_at TEXT NOT NULL, updated_at TEXT NOT NULL
    )
    """,
    """
    CREATE TABLE rights_licences (
        id INTEGER PRIMARY KEY,
        production_id INTEGER NOT NULL
            REFERENCES productions (id),
        rights_holder TEXT NOT NULL,
        territory TEXT NOT NULL DEFAULT '',
        starts_on TEXT, ends_on TEXT,
        royalty_bp INTEGER NOT NULL DEFAULT 0,
        advance_cents INTEGER,
        status TEXT NOT NULL DEFAULT 'negotiating',
        notes TEXT NOT NULL DEFAULT '',
        created_at TEXT NOT NULL, updated_at TEXT NOT NULL
    )
    """,
    "CREATE INDEX assignment_idx ON production_assignments (production_id, status)",
    "CREATE INDEX rights_idx ON rights_licences (production_id, status)",
)

