"""Integrate vocabulary redistribution algorithm with DB-loaded course data.

Loads lessons, vocabulary, and metadata from the database, runs the
constraint-based vocabulary redistribution algorithm, and optionally
writes updated lesson_vocabulary assignments back.

DB writes disabled by default. Pass --apply to execute writes.
"""

from __future__ import annotations

import argparse
import logging
from dataclasses import dataclass, field
from typing import Any

from psycopg2.extensions import connection as Connection
from psycopg2.extras import execute_values

from src.arrangement.deduplicator import VocabularyItem
from src.db.connection import close_connection, get_connection
from src.models.cefr import CEFR_LEVELS, cefr_to_parent, normalize_cefr
from src.models.topic import primary_topic as extract_primary_topic
from src.vocabulary.redistributor import (
    LessonVocabAssignment,
    RedistributionConfig,
    VocabularyLesson,
    redistribute,
)

logger = logging.getLogger(__name__)


# ---------------------------------------------------------------------------
# SQL queries
# ---------------------------------------------------------------------------

_SQL_LOAD_LESSONS = """
SELECT
    l.id,
    l.sort_order,
    cl.code AS cefr_code,
    t.name  AS topic_name,
    u.sort_order AS unit_sort_order,
    u.id AS unit_id,
    l.unit_id AS lesson_unit_id
FROM lessons l
JOIN units u       ON u.id  = l.unit_id
JOIN cefr_levels cl ON cl.id = u.cefr_level_id
LEFT JOIN topics t ON t.id  = l.topic_id
WHERE l.lesson_type = 'learning'
ORDER BY cl.sort_order, u.sort_order, l.sort_order;
"""

_SQL_LOAD_VOCABULARY = """
SELECT id, word, cefr, gse, topics
FROM v_clean_gse_vocabulary
ORDER BY gse NULLS LAST, word;
"""

_SQL_LOAD_CEFR_LEVELS = """
SELECT id, code FROM cefr_levels ORDER BY sort_order;
"""


# ---------------------------------------------------------------------------
# Dataclasses
# ---------------------------------------------------------------------------


@dataclass(frozen=True, slots=True)
class LessonRow:
    lesson_id: int
    sort_order: int
    cefr_code: str
    topic_name: str | None
    unit_sort_order: int
    unit_id: int


@dataclass(slots=True)
class RebuildResult:
    assignments_by_level: dict[str, list[LessonVocabAssignment]] = field(
        default_factory=dict
    )


# ---------------------------------------------------------------------------
# Data loading
# ---------------------------------------------------------------------------


def load_lessons(conn: Connection) -> list[LessonRow]:
    cur = conn.cursor()
    cur.execute(_SQL_LOAD_LESSONS)
    rows: list[Any] = cur.fetchall()
    cur.close()

    lessons: list[LessonRow] = []
    for row in rows:
        lesson_id, sort_order, cefr_code, topic_name, unit_sort, unit_id, _ = row
        lessons.append(
            LessonRow(
                lesson_id=lesson_id,
                sort_order=sort_order,
                cefr_code=cefr_code,
                topic_name=topic_name,
                unit_sort_order=unit_sort,
                unit_id=unit_id,
            )
        )
    return lessons


def load_vocabulary(conn: Connection) -> dict[str, list[VocabularyItem]]:
    cur = conn.cursor()
    cur.execute(_SQL_LOAD_VOCABULARY)
    rows: list[Any] = cur.fetchall()
    cur.close()

    by_level: dict[str, list[VocabularyItem]] = {lv: [] for lv in CEFR_LEVELS}

    for row in rows:
        gse_id, word, raw_cefr, gse, topics_json = row
        sub_level = normalize_cefr(raw_cefr)
        if sub_level is None:
            continue
        parent = cefr_to_parent(sub_level)
        if parent is None:
            continue
        p_topic = extract_primary_topic(topics_json)
        gse_int = int(gse) if gse is not None else None
        item = VocabularyItem(
            sense_id=str(gse_id),
            word=word or "",
            primary_topic=p_topic,
            gse=gse_int,
            sub_level=sub_level,
        )
        by_level.setdefault(parent, []).append(item)

    return by_level


def load_cefr_level_ids(conn: Connection) -> dict[str, int]:
    cur = conn.cursor()
    cur.execute(_SQL_LOAD_CEFR_LEVELS)
    rows: list[Any] = cur.fetchall()
    cur.close()
    return {code: lvl_id for lvl_id, code in rows}


# ---------------------------------------------------------------------------
# Mapping helpers
# ---------------------------------------------------------------------------


def _compute_global_sort_order(lessons: list[LessonRow]) -> dict[int, int]:
    """Assign monotonically increasing sort keys per CEFR level.

    Orders by (unit_sort_order, lesson_sort_order, lesson_id) within each
    level so the redistributor can correctly determine review eligibility.
    """
    by_level: dict[str, list[LessonRow]] = {}
    for row in lessons:
        by_level.setdefault(row.cefr_code, []).append(row)

    global_sort: dict[int, int] = {}
    for _level, level_lessons in by_level.items():
        sorted_lessons = sorted(
            level_lessons,
            key=lambda r: (r.unit_sort_order, r.sort_order, r.lesson_id),
        )
        for idx, row in enumerate(sorted_lessons, start=1):
            global_sort[row.lesson_id] = idx

    return global_sort


def _related_topics_for_unit(
    lessons: list[LessonRow],
) -> dict[int, tuple[str, ...]]:
    unit_topics: dict[int, set[str]] = {}
    for row in lessons:
        if row.topic_name:
            unit_topics.setdefault(row.unit_id, set()).add(row.topic_name)
    return {uid: tuple(sorted(topics)) for uid, topics in unit_topics.items()}


def map_to_vocabulary_lessons(
    lessons: list[LessonRow],
    global_sort: dict[int, int],
    unit_related: dict[int, tuple[str, ...]],
) -> dict[str, list[VocabularyLesson]]:
    by_level: dict[str, list[VocabularyLesson]] = {}

    for row in lessons:
        vocab_lesson = VocabularyLesson(
            lesson_id=row.lesson_id,
            sort_order=global_sort.get(row.lesson_id, row.sort_order),
            cefr_level=row.cefr_code,
            lesson_topic=row.topic_name,
            related_topics=unit_related.get(row.unit_id, ()),
        )
        by_level.setdefault(row.cefr_code, []).append(vocab_lesson)

    return by_level


# ---------------------------------------------------------------------------
# Core pipeline
# ---------------------------------------------------------------------------


def run_redistribution(
    conn: Connection,
    *,
    level_filter: str | None = None,
) -> RebuildResult:
    logger.info("Loading lessons from DB …")
    all_lessons = load_lessons(conn)
    logger.info("Loaded %d learning lessons.", len(all_lessons))

    logger.info("Loading vocabulary from v_clean_gse_vocabulary …")
    vocab_by_level = load_vocabulary(conn)
    total_vocab = sum(len(v) for v in vocab_by_level.values())
    logger.info(
        "Loaded %d vocabulary items across %d levels.", total_vocab, len(vocab_by_level)
    )

    global_sort = _compute_global_sort_order(all_lessons)
    unit_related = _related_topics_for_unit(all_lessons)
    lessons_by_level = map_to_vocabulary_lessons(all_lessons, global_sort, unit_related)

    levels_to_process = CEFR_LEVELS
    if level_filter:
        normalized = level_filter.strip().upper()
        if normalized not in CEFR_LEVELS:
            raise ValueError(
                f"Unknown CEFR level '{level_filter}'. "
                f"Must be one of: {', '.join(CEFR_LEVELS)}"
            )
        levels_to_process = [normalized]

    config = RedistributionConfig()
    result = RebuildResult()

    for level in levels_to_process:
        level_lessons = lessons_by_level.get(level, [])
        level_vocab = vocab_by_level.get(level, [])

        if not level_lessons:
            logger.info("Level %s: no learning lessons — skipping.", level)
            continue
        if not level_vocab:
            logger.info("Level %s: no vocabulary — skipping.", level)
            continue

        logger.info(
            "Level %s: %d lessons, %d vocab candidates.",
            level,
            len(level_lessons),
            len(level_vocab),
        )

        assignments = redistribute(
            lessons=level_lessons,
            vocabulary_pool=level_vocab,
            config=config,
        )
        result.assignments_by_level[level] = assignments

    return result


# ---------------------------------------------------------------------------
# Output
# ---------------------------------------------------------------------------


def print_summary(result: RebuildResult) -> None:
    print("\n" + "=" * 60)
    print("  VOCABULARY REDISTRIBUTION — DRY-RUN SUMMARY")
    print("=" * 60)

    total_new = 0
    total_review = 0
    total_lessons = 0
    total_unique = 0

    for level in CEFR_LEVELS:
        assignments = result.assignments_by_level.get(level, [])
        if not assignments:
            continue

        level_new = sum(len(a.new_vocabulary) for a in assignments)
        level_review = sum(len(a.review_vocabulary) for a in assignments)
        level_total = level_new + level_review

        unique_senses: set[str] = set()
        for a in assignments:
            for v in a.new_vocabulary:
                unique_senses.add(v.sense_id)
            for v in a.review_vocabulary:
                unique_senses.add(v.sense_id)

        new_per_lesson = [len(a.new_vocabulary) for a in assignments]
        review_per_lesson = [len(a.review_vocabulary) for a in assignments]
        avg_new = sum(new_per_lesson) / len(new_per_lesson) if new_per_lesson else 0
        avg_review = (
            sum(review_per_lesson) / len(review_per_lesson) if review_per_lesson else 0
        )
        min_new = min(new_per_lesson) if new_per_lesson else 0
        max_new = max(new_per_lesson) if new_per_lesson else 0
        min_review = min(review_per_lesson) if review_per_lesson else 0
        max_review = max(review_per_lesson) if review_per_lesson else 0

        print(f"\n  Level {level}:")
        print(f"    Lessons processed:      {len(assignments)}")
        print(f"    New vocab assignments:   {level_new}")
        print(f"    Review vocab assignments:{level_review}")
        print(f"    Total assignments:       {level_total}")
        print(f"    Unique terms used:       {len(unique_senses)}")
        print(
            f"    New per lesson:          avg={avg_new:.1f}  min={min_new}  max={max_new}"
        )
        print(
            f"    Review per lesson:       avg={avg_review:.1f}  min={min_review}  max={max_review}"
        )

        total_new += level_new
        total_review += level_review
        total_lessons += len(assignments)
        total_unique += len(unique_senses)

    print(f"\n  {'─' * 50}")
    print("  TOTALS:")
    print(f"    Lessons:        {total_lessons}")
    print(f"    New vocab:      {total_new}")
    print(f"    Review vocab:   {total_review}")
    print(f"    Total rows:     {total_new + total_review}")
    print(f"    Unique terms:   {total_unique}")
    print("=" * 60 + "\n")


# ---------------------------------------------------------------------------
# DB write (gated behind --apply)
# ---------------------------------------------------------------------------


def write_assignments(conn: Connection, result: RebuildResult) -> None:
    """Write redistributed vocabulary assignments to lesson_vocabulary.

    Verifies backup exists, DELETEs all existing rows, then INSERTs new
    assignments. Commits on success; rolls back on any error.
    """
    cur = conn.cursor()
    try:
        # Verify backup table has data before destructive operations
        cur.execute("SELECT COUNT(*) FROM lesson_vocabulary_backup_phase3;")
        backup_row = cur.fetchone()
        backup_count = backup_row[0] if backup_row else 0
        if backup_count == 0:
            raise RuntimeError(
                "Backup table lesson_vocabulary_backup_phase3 is empty or missing. "
                "Aborting to prevent data loss."
            )
        logger.info(
            "Backup verified: lesson_vocabulary_backup_phase3 has %d rows.",
            backup_count,
        )

        cur.execute("DELETE FROM lesson_vocabulary;")
        logger.info("Deleted all existing lesson_vocabulary rows.")

        insert_rows: list[tuple[int, str, int, bool]] = []
        for level in CEFR_LEVELS:
            assignments = result.assignments_by_level.get(level, [])
            for assignment in assignments:
                sort_idx = 1
                for vocab in assignment.new_vocabulary:
                    insert_rows.append(
                        (assignment.lesson_id, vocab.sense_id, sort_idx, True)
                    )
                    sort_idx += 1
                for vocab in assignment.review_vocabulary:
                    insert_rows.append(
                        (assignment.lesson_id, vocab.sense_id, sort_idx, False)
                    )
                    sort_idx += 1

        if insert_rows:
            execute_values(
                cur,
                "INSERT INTO lesson_vocabulary "
                "(lesson_id, gse_vocabulary_id, sort_order, is_new) "
                "VALUES %s ON CONFLICT DO NOTHING",
                insert_rows,
                page_size=500,
            )
            logger.info("Inserted %d lesson_vocabulary rows.", len(insert_rows))

        conn.commit()
        logger.info("All lesson_vocabulary writes committed successfully.")
    except Exception:
        conn.rollback()
        logger.exception("Write failed — rolled back.")
        raise
    finally:
        cur.close()


# ---------------------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------------------


def run(*, apply: bool = False, level: str | None = None) -> RebuildResult:
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    )

    logger.info("Starting vocab rebuild (apply=%s, level=%s)", apply, level)

    conn: Connection | None = None
    try:
        conn = get_connection()
        logger.info("Connected to database.")

        result = run_redistribution(conn, level_filter=level)
        print_summary(result)

        if apply:
            logger.info("--apply flag set — writing to database …")
            write_assignments(conn, result)
            logger.info("Database writes complete.")
        else:
            logger.info("Dry-run mode (default). Pass --apply to write to database.")

        return result

    finally:
        close_connection(conn)


def main() -> None:
    parser = argparse.ArgumentParser(
        description=(
            "Redistribute lesson vocabulary using constraint-based scoring algorithm."
        ),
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
    _ = parser.add_argument(
        "--level",
        type=str,
        default=None,
        help="Filter to a single CEFR level (e.g. A1, B2, C2).",
    )
    args = parser.parse_args()
    _ = run(apply=args.apply, level=args.level)


if __name__ == "__main__":
    main()
