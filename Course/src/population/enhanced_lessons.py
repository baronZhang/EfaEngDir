"""Generate new lesson rows: Practice, Task, Assessment, and Project.

For each unit: inserts one Practice and one Task lesson between the last
learning lesson and the review lesson.

For each module: inserts one Assessment and one Project lesson at the end
of the module's last unit.

Ordering within each unit after execution:
  learning(1..N) → practice(N+1) → task(N+2) → review(N+3)
  [+ assessment(N+4) → project(N+5) if module-boundary unit]

DB writes disabled by default. Pass --apply to execute writes.
Idempotent: skips units that already have practice/task lessons,
skips modules that already have assessment/project lessons.
"""

from __future__ import annotations

import argparse
import logging
from dataclasses import dataclass

from psycopg2.extensions import connection as Connection

from src.db.connection import close_connection, get_connection

logger = logging.getLogger(__name__)


# ---------------------------------------------------------------------------
# SQL queries
# ---------------------------------------------------------------------------

_SQL_LOAD_UNITS = """
SELECT
    u.id AS unit_id,
    u.title AS unit_title,
    u.sort_order AS unit_sort,
    u.module_id,
    m.sort_order AS module_sort,
    m.name_en AS module_name,
    (SELECT l.topic_id FROM lessons l
     WHERE l.unit_id = u.id AND l.lesson_type = 'learning'
     ORDER BY l.sort_order LIMIT 1) AS first_learning_topic_id
FROM units u
JOIN modules m ON m.id = u.module_id
ORDER BY m.sort_order, u.sort_order;
"""

_SQL_LOAD_LESSONS = """
SELECT
    l.id AS lesson_id,
    l.unit_id,
    l.title,
    l.lesson_type,
    l.sort_order
FROM lessons l
ORDER BY l.unit_id, l.sort_order;
"""

_SQL_LAST_UNIT_PER_MODULE = """
SELECT DISTINCT ON (m.id)
    m.id AS module_id,
    u.id AS last_unit_id
FROM modules m
JOIN units u ON u.module_id = m.id
ORDER BY m.id, u.sort_order DESC;
"""

_SQL_BACKFILL_TOPIC_IDS = """
UPDATE lessons l
SET topic_id = sub.first_topic_id
FROM (
    SELECT u.id AS unit_id,
        (SELECT l2.topic_id FROM lessons l2
         WHERE l2.unit_id = u.id AND l2.lesson_type = 'learning'
         ORDER BY l2.sort_order LIMIT 1) AS first_topic_id
    FROM units u
) sub
WHERE l.unit_id = sub.unit_id
  AND l.lesson_type IN ('practice', 'task', 'assessment', 'project')
  AND l.topic_id IS NULL
  AND sub.first_topic_id IS NOT NULL;
"""


# ---------------------------------------------------------------------------
# Dataclasses
# ---------------------------------------------------------------------------


@dataclass(frozen=True, slots=True)
class UnitInfo:
    unit_id: int
    unit_title: str
    unit_sort: int
    module_id: int
    module_sort: int
    module_name: str
    topic_id: int | None


@dataclass(frozen=True, slots=True)
class LessonInfo:
    lesson_id: int
    unit_id: int
    title: str
    lesson_type: str
    sort_order: int


@dataclass(frozen=True, slots=True)
class PlannedInsert:
    unit_id: int
    title: str
    lesson_type: str
    sort_order: int
    description: str
    topic_id: int | None


@dataclass(frozen=True, slots=True)
class PlannedUpdate:
    lesson_id: int
    new_sort_order: int
    reason: str


# ---------------------------------------------------------------------------
# Data loading
# ---------------------------------------------------------------------------


def load_units(conn: Connection) -> list[UnitInfo]:
    cur = conn.cursor()
    cur.execute(_SQL_LOAD_UNITS)
    rows = cur.fetchall()
    cur.close()
    return [
        UnitInfo(
            unit_id=r[0],
            unit_title=r[1],
            unit_sort=r[2],
            module_id=r[3],
            module_sort=r[4],
            module_name=r[5],
            topic_id=r[6],
        )
        for r in rows
    ]


def load_lessons(conn: Connection) -> dict[int, list[LessonInfo]]:
    """Load all lessons grouped by unit_id."""
    cur = conn.cursor()
    cur.execute(_SQL_LOAD_LESSONS)
    rows = cur.fetchall()
    cur.close()

    by_unit: dict[int, list[LessonInfo]] = {}
    for r in rows:
        info = LessonInfo(
            lesson_id=r[0], unit_id=r[1], title=r[2], lesson_type=r[3], sort_order=r[4]
        )
        by_unit.setdefault(info.unit_id, []).append(info)
    return by_unit


def load_last_units_per_module(conn: Connection) -> dict[int, int]:
    """Return {module_id: last_unit_id}."""
    cur = conn.cursor()
    cur.execute(_SQL_LAST_UNIT_PER_MODULE)
    rows = cur.fetchall()
    cur.close()
    return {r[0]: r[1] for r in rows}


# ---------------------------------------------------------------------------
# Planning
# ---------------------------------------------------------------------------


def plan_changes(
    units: list[UnitInfo],
    lessons_by_unit: dict[int, list[LessonInfo]],
    last_unit_per_module: dict[int, int],
) -> tuple[list[PlannedInsert], list[PlannedUpdate]]:
    """Compute all inserts and sort_order updates needed.

    Idempotent: skips units/modules that already have the target lesson types.
    """
    inserts: list[PlannedInsert] = []
    updates: list[PlannedUpdate] = []

    module_names: dict[int, str] = {}
    for u in units:
        module_names[u.module_id] = u.module_name

    for unit in units:
        unit_lessons = lessons_by_unit.get(unit.unit_id, [])
        if not unit_lessons:
            logger.warning("Unit %d has no lessons — skipping.", unit.unit_id)
            continue

        existing_types = {ll.lesson_type for ll in unit_lessons}

        # --- Practice + Task per unit ---
        if "practice" in existing_types and "task" in existing_types:
            logger.debug("Unit %d already has practice+task — skipping.", unit.unit_id)
        else:
            review_lessons = [ll for ll in unit_lessons if ll.lesson_type == "review"]
            learning_lessons = [
                ll for ll in unit_lessons if ll.lesson_type == "learning"
            ]

            if not learning_lessons:
                logger.warning(
                    "Unit %d has no learning lessons — skipping practice/task.",
                    unit.unit_id,
                )
                continue

            max_learning_sort = max(ll.sort_order for ll in learning_lessons)

            # New lessons go right after last learning lesson
            practice_sort = max_learning_sort + 1
            task_sort = max_learning_sort + 2

            # Check if practice_sort or task_sort collide with existing
            # non-practice/non-task lessons — shift them up
            shift_amount = 2  # we're inserting 2 lessons
            for ll in unit_lessons:
                if ll.lesson_type in ("practice", "task"):
                    continue  # skip if somehow partially exists
                if ll.sort_order > max_learning_sort:
                    updates.append(
                        PlannedUpdate(
                            lesson_id=ll.lesson_id,
                            new_sort_order=ll.sort_order + shift_amount,
                            reason=(
                                f"Shift {ll.lesson_type} lesson {ll.lesson_id} "
                                f"from sort {ll.sort_order} to "
                                f"{ll.sort_order + shift_amount} "
                                f"(making room for practice+task in unit {unit.unit_id})"
                            ),
                        )
                    )

            if "practice" not in existing_types:
                inserts.append(
                    PlannedInsert(
                        unit_id=unit.unit_id,
                        title=f"Practice: {unit.unit_title}",
                        lesson_type="practice",
                        sort_order=practice_sort,
                        description=(f"Practice lesson for unit '{unit.unit_title}'"),
                        topic_id=unit.topic_id,
                    )
                )
            if "task" not in existing_types:
                inserts.append(
                    PlannedInsert(
                        unit_id=unit.unit_id,
                        title=f"Task: {unit.unit_title}",
                        lesson_type="task",
                        sort_order=task_sort,
                        description=(f"Task lesson for unit '{unit.unit_title}'"),
                        topic_id=unit.topic_id,
                    )
                )

        # --- Assessment + Project at module boundary ---
        is_last_unit = last_unit_per_module.get(unit.module_id) == unit.unit_id
        if not is_last_unit:
            continue

        if "assessment" in existing_types and "project" in existing_types:
            logger.debug(
                "Unit %d (module boundary) already has assessment+project — skipping.",
                unit.unit_id,
            )
            continue

        # Compute the max sort_order AFTER planned inserts and updates for this unit
        max_sort_after = max(ll.sort_order for ll in unit_lessons)
        # Account for the shift we just planned
        if any(u.lesson_id in {ll.lesson_id for ll in unit_lessons} for u in updates):
            # There were shifts — max sort increased by shift_amount
            max_sort_after += 2
        # Also account for practice/task inserts
        practice_task_inserts = [
            i
            for i in inserts
            if i.unit_id == unit.unit_id and i.lesson_type in ("practice", "task")
        ]
        if practice_task_inserts:
            max_sort_after = max(
                max_sort_after, max(i.sort_order for i in practice_task_inserts)
            )
        # Also check for already-shifted review
        for upd in updates:
            for ll in unit_lessons:
                if ll.lesson_id == upd.lesson_id:
                    max_sort_after = max(max_sort_after, upd.new_sort_order)

        module_name = module_names.get(unit.module_id, f"Module {unit.module_id}")

        if "assessment" not in existing_types:
            inserts.append(
                PlannedInsert(
                    unit_id=unit.unit_id,
                    title=f"Assessment: {module_name}",
                    lesson_type="assessment",
                    sort_order=max_sort_after + 1,
                    description=(
                        f"Module assessment for '{module_name}' "
                        f"at boundary unit {unit.unit_id}"
                    ),
                    topic_id=unit.topic_id,
                )
            )
        if "project" not in existing_types:
            inserts.append(
                PlannedInsert(
                    unit_id=unit.unit_id,
                    title=f"Project: {module_name}",
                    lesson_type="project",
                    sort_order=max_sort_after + 2,
                    description=(
                        f"Module project for '{module_name}' "
                        f"at boundary unit {unit.unit_id}"
                    ),
                    topic_id=unit.topic_id,
                )
            )

    return inserts, updates


# ---------------------------------------------------------------------------
# Dry-run summary
# ---------------------------------------------------------------------------


def print_summary(inserts: list[PlannedInsert], updates: list[PlannedUpdate]) -> None:
    print("\n" + "=" * 65)
    print("  ENHANCED LESSONS — PLAN SUMMARY")
    print("=" * 65)

    type_counts: dict[str, int] = {}
    for ins in inserts:
        type_counts[ins.lesson_type] = type_counts.get(ins.lesson_type, 0) + 1

    print(f"\n  New lessons to INSERT: {len(inserts)}")
    for lt, ct in sorted(type_counts.items()):
        print(f"    {lt:15s}: {ct}")

    print(f"\n  Existing lessons to UPDATE (sort_order shift): {len(updates)}")

    if inserts:
        print("\n  Sample inserts (first 10):")
        for ins in inserts[:10]:
            print(
                f"    unit={ins.unit_id}  sort={ins.sort_order}  "
                f"type={ins.lesson_type:12s}  title='{ins.title}'"
            )
        if len(inserts) > 10:
            print(f"    ... and {len(inserts) - 10} more")

    if updates:
        print("\n  Sample sort_order shifts (first 10):")
        for upd in updates[:10]:
            print(
                f"    lesson={upd.lesson_id}  → sort={upd.new_sort_order}  ({upd.reason})"
            )
        if len(updates) > 10:
            print(f"    ... and {len(updates) - 10} more")

    print("=" * 65 + "\n")


# ---------------------------------------------------------------------------
# DB write
# ---------------------------------------------------------------------------


def apply_changes(
    conn: Connection,
    inserts: list[PlannedInsert],
    updates: list[PlannedUpdate],
) -> None:
    """Execute all planned inserts and updates in a single transaction."""
    cur = conn.cursor()
    try:
        for upd in updates:
            cur.execute(
                "UPDATE lessons SET sort_order = %s WHERE id = %s;",
                (upd.new_sort_order, upd.lesson_id),
            )
        if updates:
            logger.info("Updated sort_order for %d existing lessons.", len(updates))

        for ins in inserts:
            cur.execute(
                "INSERT INTO lessons (unit_id, title, lesson_type, sort_order, "
                "description, estimated_duration_minutes, topic_id) "
                "VALUES (%s, %s, %s, %s, %s, %s, %s);",
                (
                    ins.unit_id,
                    ins.title,
                    ins.lesson_type,
                    ins.sort_order,
                    ins.description,
                    5,
                    ins.topic_id,
                ),
            )
        if inserts:
            logger.info("Inserted %d new lessons.", len(inserts))

        conn.commit()
        logger.info("All changes committed successfully.")
    except Exception:
        conn.rollback()
        logger.exception("Apply failed — rolled back.")
        raise
    finally:
        cur.close()


def backfill_topic_ids(conn: Connection) -> int:
    """Set topic_id on existing practice/task/assessment/project lessons that lack one."""
    cur = conn.cursor()
    try:
        cur.execute(_SQL_BACKFILL_TOPIC_IDS)
        backfilled = cur.rowcount
        conn.commit()
        logger.info("Backfilled topic_id for %d lessons.", backfilled)
        return backfilled
    except Exception:
        conn.rollback()
        logger.exception("Backfill failed — rolled back.")
        raise
    finally:
        cur.close()


# ---------------------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------------------


def run(*, apply: bool = False) -> tuple[list[PlannedInsert], list[PlannedUpdate]]:
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    )

    logger.info("Starting enhanced_lessons (apply=%s)", apply)

    conn: Connection | None = None
    try:
        conn = get_connection()
        logger.info("Connected to database.")

        units = load_units(conn)
        logger.info("Loaded %d units.", len(units))

        lessons_by_unit = load_lessons(conn)
        total_lessons = sum(len(v) for v in lessons_by_unit.values())
        logger.info(
            "Loaded %d lessons across %d units.", total_lessons, len(lessons_by_unit)
        )

        last_unit_per_module = load_last_units_per_module(conn)
        logger.info("Identified %d module boundary units.", len(last_unit_per_module))

        inserts, updates = plan_changes(units, lessons_by_unit, last_unit_per_module)
        print_summary(inserts, updates)

        if apply:
            if not inserts and not updates:
                logger.info("Nothing to apply — all lessons already exist.")
            else:
                logger.info("--apply flag set — writing to database …")
                apply_changes(conn, inserts, updates)
                logger.info("Database writes complete.")
            backfill_topic_ids(conn)
        else:
            logger.info("Dry-run mode (default). Pass --apply to write to database.")

        return inserts, updates

    finally:
        close_connection(conn)


def main() -> None:
    parser = argparse.ArgumentParser(
        description=("Generate Practice, Task, Assessment, and Project lesson rows."),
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
