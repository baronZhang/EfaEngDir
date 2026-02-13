"""Define and populate 2 learner paths: Speak for Life & Grammar for Tests.

Creates curriculum_paths, path_nodes (module/unit/lesson), and lesson_variants
for practice + task lessons.

Module ordering differs between paths:
  - Speak for Life (scenario-first): communicative/topical modules first
  - Grammar for Tests (form-first): structural-grammar modules first

Both paths share the same lesson IDs — only module/unit ordering and
practice/task variant metadata differ.

DB writes disabled by default. Pass --apply to execute writes.
Idempotent: skips paths that already exist (by slug); uses ON CONFLICT
for nodes and variants.
"""

from __future__ import annotations

import argparse
import logging
from dataclasses import dataclass, field

from psycopg2.extensions import connection as Connection
from psycopg2.extras import execute_values

from src.db.connection import close_connection, get_connection

logger = logging.getLogger(__name__)


PATH_DEFINITIONS = [
    {
        "name": "Speak for Life",
        "slug": "speak-for-life",
        "description": (
            "A communicative, scenario-first path that prioritises real-world "
            "fluency, conversation, and role-play. Module ordering foregrounds "
            "topical/interpersonal themes before formal grammar structures."
        ),
        "focus_type": "scenario-first",
    },
    {
        "name": "Grammar for Tests",
        "slug": "grammar-for-tests",
        "description": (
            "A form-first path that prioritises grammar accuracy and test "
            "preparation. Module ordering progresses from simpler grammatical "
            "structures to more complex ones within each CEFR level."
        ),
        "focus_type": "form-first",
    },
]

# ---------------------------------------------------------------------------
# Module ordering per path per CEFR level
# Keys are module DB IDs.  Values = order within that CEFR level for each path.
#
# "Speak for Life" (scenario-first): people/communication modules first,
#   grammar-heavy modules later.
# "Grammar for Tests" (form-first): simple-structure modules first (determiners,
#   adjectives), complex-structure modules later (clauses, modality, discourse).
# ---------------------------------------------------------------------------

# Speak for Life: communicative/topical first
# Grammar for Tests: grammar-complexity first (simple forms → complex structures)

# Module IDs from DB:
# A1: 3=Me&People, 4=DailyRoutines, 5=Home&Things, 6=FriendlyConversation,
#     7=Ability/Plans, 8=ClearMeaning
# A2: 9=People&Products, 10=Home/Shopping, 11=RoutineTasks, 12=Plans/Possibilities,
#     13=Questions/Problems, 14=PastMoments, 15=ConnectedIdeas, 16=Services
# B1: 17=WorkStudy, 18=DescribingPeople, 19=EfficientDaily, 20=PlanningDuty,
#     21=ProblemSolving, 22=Narratives, 23=Processes, 24=ComplexArguments,
#     25=Reference, 26=Collaboration
# B2: 27=ProfProfiles, 28=FormalReporting, 29=StrategyRisk, 30=Negotiation,
#     31=CaseHistories, 32=PolicyProcess, 33=RealTimeOps, 34=PublicArgument,
#     35=Services/Nav
# C1: 36=Identity, 37=HighPerformance, 38=StructuredArgument, 39=Influence,
#     40=Policy, 41=StrategicTime, 42=MediaNarrative, 43=Precision
# C2: 44=CulturalCritique, 45=AdvancedArgument, 46=FormalReference,
#     47=StrategicPossibility, 48=ScenarioPlanning, 49=InstitutionalProcess,
#     50=NuancedOpposition

# Maps: module_id -> order_index within CEFR level (1-based)
_SPEAK_FOR_LIFE_ORDER: dict[int, int] = {
    # A1: people → daily → conversation → home → ability → clarity
    3: 1,
    4: 2,
    6: 3,
    5: 4,
    7: 5,
    8: 6,
    # A2: people → past → plans → routine → services → questions → shopping → connected
    9: 1,
    14: 2,
    12: 3,
    11: 4,
    16: 5,
    13: 6,
    10: 7,
    15: 8,
    # B1: work → collab → problem → narratives → describe → efficient → processes → planning → arguments → reference
    17: 1,
    26: 2,
    21: 3,
    22: 4,
    18: 5,
    19: 6,
    23: 7,
    20: 8,
    24: 9,
    25: 10,
    # B2: profiles → negotiation → reporting → realtime → casehistory → strategy → services → publicarg → policy
    27: 1,
    30: 2,
    28: 3,
    33: 4,
    31: 5,
    29: 6,
    35: 7,
    34: 8,
    32: 9,
    # C1: identity → interaction → influence → media → argument → strategic → policy → precision
    36: 1,
    37: 2,
    39: 3,
    42: 4,
    38: 5,
    41: 6,
    40: 7,
    43: 8,
    # C2: cultural → scenario → institutional → possibility → argument → opposition → reference
    44: 1,
    48: 2,
    49: 3,
    47: 4,
    45: 5,
    50: 6,
    46: 7,
}

_GRAMMAR_FOR_TESTS_ORDER: dict[int, int] = {
    # A1: home(adj/det) → clarity(adv/neg) → people(nouns/pronouns) → daily(present/verbs) → conversation(clauses/conj) → ability(modal/future)
    5: 1,
    8: 2,
    3: 3,
    4: 4,
    6: 5,
    7: 6,
    # A2: people(adj) → shopping(det/pronouns) → routine(present/verbs) → past(adv/past) → questions(neg/q) → plans(future/modals) → connected(clauses) → services(passives/prep)
    9: 1,
    10: 2,
    11: 3,
    14: 4,
    13: 5,
    12: 6,
    15: 7,
    16: 8,
    # B1: describe(adj) → efficient(adv/present/verbs) → reference(det/pronouns) → collab(conj/focus) → work(discourse/reported) → narratives(past) → processes(passives/prep) → arguments(clauses) → planning(future/modals) → problem(neg/q)
    18: 1,
    19: 2,
    25: 3,
    26: 4,
    17: 5,
    22: 6,
    23: 7,
    24: 8,
    20: 9,
    21: 10,
    # B2: profiles(adj/nouns) → realtime(adv/present/verbs) → policy(det/passives) → negotiation(conj/neg) → reporting(discourse/reported) → casehistory(past) → services(prep/pronouns) → publicarg(clauses/focus) → strategy(future/modals)
    27: 1,
    33: 2,
    32: 3,
    30: 4,
    28: 5,
    31: 6,
    35: 7,
    34: 8,
    29: 9,
    # C1: identity(adj/nouns) → precision(adv/pronouns) → argument(clauses/conj/focus) → influence(modal/neg) → policy(det/passives) → strategic(future/past) → media(discourse/questions) → interaction(present/verbs)
    36: 1,
    43: 2,
    38: 3,
    39: 4,
    40: 5,
    41: 6,
    42: 7,
    37: 8,
    # C2: cultural(adj/focus) → reference(det/pronouns) → argument(clauses/conj) → possibility(modal) → scenario(future/past) → institutional(adv/passives) → opposition(neg/alternatives)
    44: 1,
    46: 2,
    45: 3,
    47: 4,
    48: 5,
    49: 6,
    50: 7,
}

# Lesson variant metadata by path
_VARIANT_META: dict[str, dict[str, dict[str, str]]] = {
    "speak-for-life": {
        "practice": {
            "variant_type": "fluency",
            "practice_focus": "fluency drill",
            "description": (
                "Scenario-based fluency practice: conversation, role-play, "
                "and communicative drills emphasising natural production."
            ),
        },
        "task": {
            "variant_type": "scenario",
            "practice_focus": "scenario roleplay",
            "description": (
                "Real-world scenario task: accomplish a communicative goal "
                "through interactive dialogue, negotiation, or presentation."
            ),
        },
    },
    "grammar-for-tests": {
        "practice": {
            "variant_type": "accuracy",
            "practice_focus": "accuracy drill",
            "description": (
                "Form-focused accuracy practice: gap-fill, error correction, "
                "transformation exercises targeting grammatical precision."
            ),
        },
        "task": {
            "variant_type": "test-prep",
            "practice_focus": "grammar exercise",
            "description": (
                "Test-preparation task: structured grammar exercises, "
                "sentence completion, and controlled practice with scoring."
            ),
        },
    },
}


# ---------------------------------------------------------------------------
# SQL queries
# ---------------------------------------------------------------------------

_SQL_LOAD_MODULES = """
SELECT m.id, m.name_en, m.cefr_level_id, m.sort_order,
       cl.code AS cefr, cl.sort_order AS cefr_sort
FROM modules m
JOIN cefr_levels cl ON cl.id = m.cefr_level_id
ORDER BY cl.sort_order, m.sort_order;
"""

_SQL_LOAD_UNITS = """
SELECT u.id, u.module_id, u.sort_order
FROM units u
JOIN modules m ON m.id = u.module_id
ORDER BY m.cefr_level_id, m.sort_order, u.sort_order;
"""

_SQL_LOAD_LESSONS = """
SELECT l.id, l.unit_id, l.lesson_type, l.sort_order
FROM lessons l
ORDER BY l.unit_id, l.sort_order;
"""

_SQL_EXISTING_PATHS = """
SELECT id, slug FROM curriculum_paths;
"""

_SQL_INSERT_PATH = """
INSERT INTO curriculum_paths (name, slug, description, focus_type)
VALUES (%s, %s, %s, %s)
RETURNING id;
"""

_SQL_PATH_BY_SLUG = """
SELECT id FROM curriculum_paths WHERE slug = %s;
"""


# ---------------------------------------------------------------------------
# Dataclasses
# ---------------------------------------------------------------------------


@dataclass(frozen=True, slots=True)
class ModuleInfo:
    module_id: int
    name_en: str
    cefr_level_id: int
    sort_order: int
    cefr_code: str
    cefr_sort: int


@dataclass(frozen=True, slots=True)
class UnitInfo:
    unit_id: int
    module_id: int
    sort_order: int


@dataclass(frozen=True, slots=True)
class LessonInfo:
    lesson_id: int
    unit_id: int
    lesson_type: str
    sort_order: int


@dataclass(frozen=True, slots=True)
class PathNodeRow:
    """Row ready for path_nodes INSERT."""

    path_id: str  # uuid
    module_id: int | None
    unit_id: int | None
    lesson_id: int | None
    node_type: str
    order_index: int


@dataclass(frozen=True, slots=True)
class VariantRow:
    """Row ready for lesson_variants INSERT."""

    lesson_id: int
    path_id: str  # uuid
    variant_type: str
    practice_focus: str
    description: str


@dataclass(slots=True)
class PlanResult:
    """Holds everything the plan phase produces."""

    paths_to_create: list[dict[str, str]] = field(default_factory=list)
    path_nodes: list[PathNodeRow] = field(default_factory=list)
    variants: list[VariantRow] = field(default_factory=list)
    skipped_paths: list[str] = field(default_factory=list)


# ---------------------------------------------------------------------------
# Data loading
# ---------------------------------------------------------------------------


def load_modules(conn: Connection) -> list[ModuleInfo]:
    cur = conn.cursor()
    cur.execute(_SQL_LOAD_MODULES)
    rows = cur.fetchall()
    cur.close()
    return [
        ModuleInfo(
            module_id=r[0],
            name_en=r[1],
            cefr_level_id=r[2],
            sort_order=r[3],
            cefr_code=r[4],
            cefr_sort=r[5],
        )
        for r in rows
    ]


def load_units(conn: Connection) -> list[UnitInfo]:
    cur = conn.cursor()
    cur.execute(_SQL_LOAD_UNITS)
    rows = cur.fetchall()
    cur.close()
    return [UnitInfo(unit_id=r[0], module_id=r[1], sort_order=r[2]) for r in rows]


def load_lessons(conn: Connection) -> list[LessonInfo]:
    cur = conn.cursor()
    cur.execute(_SQL_LOAD_LESSONS)
    rows = cur.fetchall()
    cur.close()
    return [
        LessonInfo(lesson_id=r[0], unit_id=r[1], lesson_type=r[2], sort_order=r[3])
        for r in rows
    ]


def load_existing_paths(conn: Connection) -> dict[str, str]:
    """Return {slug: uuid_str}."""
    cur = conn.cursor()
    cur.execute(_SQL_EXISTING_PATHS)
    rows = cur.fetchall()
    cur.close()
    return {slug: str(pid) for pid, slug in rows}


# ---------------------------------------------------------------------------
# Planning
# ---------------------------------------------------------------------------


def _build_module_order(
    modules: list[ModuleInfo],
    order_map: dict[int, int],
) -> list[ModuleInfo]:
    """Sort modules according to the given order_map.

    Modules not in the map keep their original sort_order as fallback.
    """

    def sort_key(m: ModuleInfo) -> tuple[int, int]:
        return (m.cefr_sort, order_map.get(m.module_id, m.sort_order))

    return sorted(modules, key=sort_key)


def plan_all(
    modules: list[ModuleInfo],
    units: list[UnitInfo],
    lessons: list[LessonInfo],
    existing_paths: dict[str, str],
) -> PlanResult:
    """Build the complete plan for both paths."""
    result = PlanResult()

    # Index units by module_id
    units_by_module: dict[int, list[UnitInfo]] = {}
    for u in units:
        units_by_module.setdefault(u.module_id, []).append(u)

    # Index lessons by unit_id
    lessons_by_unit: dict[int, list[LessonInfo]] = {}
    for le in lessons:
        lessons_by_unit.setdefault(le.unit_id, []).append(le)

    # Module order maps per path slug
    order_maps: dict[str, dict[int, int]] = {
        "speak-for-life": _SPEAK_FOR_LIFE_ORDER,
        "grammar-for-tests": _GRAMMAR_FOR_TESTS_ORDER,
    }

    for path_def in PATH_DEFINITIONS:
        slug = path_def["slug"]
        path_id = existing_paths.get(slug)

        if path_id is not None:
            # Path already exists — use its id for nodes/variants
            result.skipped_paths.append(slug)
            logger.info("Path '%s' already exists (id=%s) — reusing.", slug, path_id)
        else:
            # Need to create this path
            result.paths_to_create.append(path_def)
            # path_id will be assigned during apply; use slug as placeholder
            path_id = f"__placeholder__{slug}"

        order_map = order_maps[slug]
        ordered_modules = _build_module_order(modules, order_map)

        # Build nodes: module → unit → lesson
        global_order = 0

        for mod in ordered_modules:
            global_order += 1
            result.path_nodes.append(
                PathNodeRow(
                    path_id=path_id,
                    module_id=mod.module_id,
                    unit_id=None,
                    lesson_id=None,
                    node_type="module",
                    order_index=global_order,
                )
            )

            mod_units = units_by_module.get(mod.module_id, [])
            # Units within a module keep their original sort_order
            mod_units_sorted = sorted(mod_units, key=lambda u: u.sort_order)

            for unit in mod_units_sorted:
                global_order += 1
                result.path_nodes.append(
                    PathNodeRow(
                        path_id=path_id,
                        module_id=None,
                        unit_id=unit.unit_id,
                        lesson_id=None,
                        node_type="unit",
                        order_index=global_order,
                    )
                )

                unit_lessons = lessons_by_unit.get(unit.unit_id, [])
                unit_lessons_sorted = sorted(unit_lessons, key=lambda l: l.sort_order)

                for lesson in unit_lessons_sorted:
                    global_order += 1
                    result.path_nodes.append(
                        PathNodeRow(
                            path_id=path_id,
                            module_id=None,
                            unit_id=None,
                            lesson_id=lesson.lesson_id,
                            node_type="lesson",
                            order_index=global_order,
                        )
                    )

        # Build lesson variants for practice + task lessons
        variant_meta = _VARIANT_META[slug]
        for lesson in lessons:
            if lesson.lesson_type not in ("practice", "task"):
                continue
            meta = variant_meta[lesson.lesson_type]
            result.variants.append(
                VariantRow(
                    lesson_id=lesson.lesson_id,
                    path_id=path_id,
                    variant_type=meta["variant_type"],
                    practice_focus=meta["practice_focus"],
                    description=meta["description"],
                )
            )

    return result


# ---------------------------------------------------------------------------
# Dry-run summary
# ---------------------------------------------------------------------------


def print_summary(plan: PlanResult) -> None:
    print("\n" + "=" * 65)
    print("  LEARNER PATHS — PLAN SUMMARY")
    print("=" * 65)

    print(f"\n  Paths to create:  {len(plan.paths_to_create)}")
    for p in plan.paths_to_create:
        print(f"    • {p['name']} (slug={p['slug']}, focus={p['focus_type']})")

    if plan.skipped_paths:
        print(f"\n  Paths already existing (reused): {len(plan.skipped_paths)}")
        for s in plan.skipped_paths:
            print(f"    • {s}")

    # Node counts by path and type
    node_by_path_type: dict[str, dict[str, int]] = {}
    for n in plan.path_nodes:
        pid = n.path_id
        node_by_path_type.setdefault(pid, {}).setdefault(n.node_type, 0)
        node_by_path_type[pid][n.node_type] += 1

    print(f"\n  Total path_nodes to insert: {len(plan.path_nodes)}")
    for pid, types in node_by_path_type.items():
        label = (
            pid
            if not pid.startswith("__placeholder__")
            else pid.replace("__placeholder__", "")
        )
        print(f"    Path '{label}':")
        for nt in ("module", "unit", "lesson"):
            print(f"      {nt:10s}: {types.get(nt, 0)}")

    # Variant counts
    var_by_path: dict[str, int] = {}
    for v in plan.variants:
        pid = v.path_id
        var_by_path[pid] = var_by_path.get(pid, 0) + 1

    print(f"\n  Total lesson_variants to insert: {len(plan.variants)}")
    for pid, ct in var_by_path.items():
        label = (
            pid
            if not pid.startswith("__placeholder__")
            else pid.replace("__placeholder__", "")
        )
        print(f"    Path '{label}': {ct} variants")

    # Verify ordering differs
    mod_orders: dict[str, list[int | None]] = {}
    for n in plan.path_nodes:
        if n.node_type == "module":
            mod_orders.setdefault(n.path_id, []).append(n.module_id)

    paths = list(mod_orders.keys())
    if len(paths) == 2:
        seq1 = mod_orders[paths[0]]
        seq2 = mod_orders[paths[1]]
        differs = seq1 != seq2
        print(f"\n  Module ordering differs between paths: {differs}")
        if differs:
            # Show first divergence
            for i, (a, b) in enumerate(zip(seq1, seq2)):
                if a != b:
                    print(
                        f"    First divergence at position {i + 1}: "
                        f"module {a} vs module {b}"
                    )
                    break

    print("=" * 65 + "\n")


# ---------------------------------------------------------------------------
# DB write
# ---------------------------------------------------------------------------


def apply_plan(conn: Connection, plan: PlanResult) -> None:
    """Execute all planned writes in a single transaction."""
    cur = conn.cursor()
    try:
        # 1. Create paths and collect uuid mappings
        slug_to_uuid: dict[str, str] = {}

        # Reuse existing path IDs from the plan
        for node in plan.path_nodes:
            if not node.path_id.startswith("__placeholder__"):
                # Already an existing UUID
                slug_to_uuid.setdefault(node.path_id, node.path_id)

        for path_def in plan.paths_to_create:
            slug = path_def["slug"]
            # Idempotent: check again inside transaction
            cur.execute(_SQL_PATH_BY_SLUG, (slug,))
            existing = cur.fetchone()
            if existing:
                slug_to_uuid[slug] = str(existing[0])
                logger.info(
                    "Path '%s' found during apply (race-safe) — reusing id %s.",
                    slug,
                    existing[0],
                )
            else:
                cur.execute(
                    _SQL_INSERT_PATH,
                    (
                        path_def["name"],
                        path_def["slug"],
                        path_def["description"],
                        path_def["focus_type"],
                    ),
                )
                row = cur.fetchone()
                assert row is not None, f"INSERT RETURNING failed for path '{slug}'"
                slug_to_uuid[slug] = str(row[0])
                logger.info("Created path '%s' → id %s.", slug, row[0])

        # Build a placeholder-to-real-uuid map
        placeholder_map: dict[str, str] = {}
        for slug, real_uuid in slug_to_uuid.items():
            placeholder_map[f"__placeholder__{slug}"] = real_uuid
            placeholder_map[real_uuid] = real_uuid  # identity for existing

        def resolve_path_id(pid: str) -> str:
            return placeholder_map.get(pid, pid)

        # 2. Delete existing nodes/variants for these paths (idempotent rebuild)
        for real_uuid in slug_to_uuid.values():
            cur.execute("DELETE FROM path_nodes WHERE path_id = %s;", (real_uuid,))
            deleted_nodes = cur.rowcount
            cur.execute("DELETE FROM lesson_variants WHERE path_id = %s;", (real_uuid,))
            deleted_variants = cur.rowcount
            if deleted_nodes or deleted_variants:
                logger.info(
                    "Cleared %d existing nodes and %d variants for path %s.",
                    deleted_nodes,
                    deleted_variants,
                    real_uuid,
                )

        # 3. Insert path_nodes
        node_rows = [
            (
                resolve_path_id(n.path_id),
                n.lesson_id,
                n.unit_id,
                n.module_id,
                n.node_type,
                n.order_index,
                False,  # is_optional
            )
            for n in plan.path_nodes
        ]
        if node_rows:
            execute_values(
                cur,
                "INSERT INTO path_nodes "
                "(path_id, lesson_id, unit_id, module_id, node_type, order_index, is_optional) "
                "VALUES %s",
                node_rows,
                page_size=500,
            )
            logger.info("Inserted %d path_nodes.", len(node_rows))

        # 4. Insert lesson_variants
        variant_rows = [
            (
                v.lesson_id,
                resolve_path_id(v.path_id),
                v.variant_type,
                v.practice_focus,
                v.description,
            )
            for v in plan.variants
        ]
        if variant_rows:
            execute_values(
                cur,
                "INSERT INTO lesson_variants "
                "(lesson_id, path_id, variant_type, practice_focus, description) "
                "VALUES %s "
                "ON CONFLICT (lesson_id, path_id) DO UPDATE SET "
                "variant_type = EXCLUDED.variant_type, "
                "practice_focus = EXCLUDED.practice_focus, "
                "description = EXCLUDED.description",
                variant_rows,
                page_size=500,
            )
            logger.info("Inserted %d lesson_variants.", len(variant_rows))

        conn.commit()
        logger.info("All learner-path changes committed successfully.")
    except Exception:
        conn.rollback()
        logger.exception("Apply failed — rolled back.")
        raise
    finally:
        cur.close()


# ---------------------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------------------


def run(*, apply: bool = False) -> PlanResult:
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    )

    logger.info("Starting learner_paths (apply=%s)", apply)

    conn: Connection | None = None
    try:
        conn = get_connection()
        logger.info("Connected to database.")

        modules = load_modules(conn)
        logger.info("Loaded %d modules.", len(modules))

        units = load_units(conn)
        logger.info("Loaded %d units.", len(units))

        lessons = load_lessons(conn)
        logger.info("Loaded %d lessons.", len(lessons))

        existing_paths = load_existing_paths(conn)
        logger.info("Found %d existing curriculum paths.", len(existing_paths))

        plan = plan_all(modules, units, lessons, existing_paths)
        print_summary(plan)

        if apply:
            if not plan.paths_to_create and not plan.path_nodes:
                logger.info("Nothing to apply — paths fully populated.")
            else:
                logger.info("--apply flag set — writing to database …")
                apply_plan(conn, plan)
                logger.info("Database writes complete.")
        else:
            logger.info("Dry-run mode (default). Pass --apply to write to database.")

        return plan

    finally:
        close_connection(conn)


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Define and populate 2 learner paths with path_nodes and lesson_variants.",
    )
    mode_group = parser.add_mutually_exclusive_group()
    _ = mode_group.add_argument(
        "--apply",
        action="store_true",
        default=False,
        help="Actually write to the database. Default is dry-run (read-only).",
    )
    _ = mode_group.add_argument(
        "--dry-run",
        action="store_true",
        default=False,
        help="Read-only mode (default). No database writes.",
    )
    args = parser.parse_args()
    _ = run(apply=args.apply)


if __name__ == "__main__":
    main()
