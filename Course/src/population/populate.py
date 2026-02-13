"""Course data population orchestrator.

DB writes disabled by default. Pass --apply to execute INSERTs.
"""

from __future__ import annotations

import argparse
import logging
import uuid
from dataclasses import dataclass, field
from typing import Any

from psycopg2.extensions import connection as Connection
from psycopg2.extras import execute_values

from src.arrangement.deduplicator import Deduplicator, VocabularyItem
from src.arrangement.grammar_tree_builder import build_grammar_tree
from src.arrangement.lesson_builder import GrammarItem, LessonBuilder, LessonPlan
from src.arrangement.level_planner import LevelPlanner
from src.arrangement.unit_builder import UnitBuilder, UnitPlan
from src.db.connection import get_connection, close_connection
from src.models.cefr import CEFR_LEVELS, cefr_to_parent, normalize_cefr
from src.models.topic import primary_topic as extract_primary_topic

logger = logging.getLogger(__name__)

_SQL_LOAD_VOCABULARY = """
SELECT id, word, cefr, gse, topics
FROM v_clean_gse_vocabulary
ORDER BY gse NULLS LAST, word;
"""

_SQL_LOAD_GRAMMAR = """
SELECT id, grammar_topic, cefr, gse
FROM v_clean_gse_grammar
ORDER BY gse NULLS LAST, grammar_topic;
"""

_SQL_LOAD_EGP_GRAMMAR = """
SELECT
    id,
    super_category,
    sub_category,
    cefr_level,
    can_do_statement,
    guideword,
    example
FROM egp_grammar_items
ORDER BY item_number;
"""

_SQL_LOAD_LEARNING_OBJECTIVES = """
SELECT id, descriptor, cefr, gse
FROM v_clean_gse_learning_objectives
ORDER BY gse NULLS LAST;
"""

_SQL_LOAD_CEFR_LEVELS = """
SELECT id, code FROM cefr_levels ORDER BY sort_order;
"""

_SQL_LOAD_TOPICS = """
SELECT id, name FROM topics ORDER BY sort_order;
"""


@dataclass(frozen=True, slots=True)
class UnitPayload:
    id: str
    cefr_level_id: int
    topic_id: int | None
    title: str
    description: str | None
    sort_order: int
    sub_level_code: str | None
    gse_learning_objective_id: str | None
    grammar_super_category: str | None = None
    grammar_sub_category: str | None = None


@dataclass(frozen=True, slots=True)
class LessonPayload:
    id: str
    unit_id: str
    title: str
    description: str | None
    sort_order: int
    lesson_type: str
    topic_id: int | None = None


@dataclass(frozen=True, slots=True)
class LessonVocabPayload:
    lesson_id: str
    gse_vocabulary_id: str
    sort_order: int
    is_new: bool


@dataclass(frozen=True, slots=True)
class LessonGrammarPayload:
    lesson_id: str
    egp_grammar_item_id: str
    sort_order: int
    is_new: bool


@dataclass(frozen=True, slots=True)
class VocabPoolPayload:
    cefr_level_id: int
    topic_id: int | None
    gse_vocabulary_id: str
    pool_type: str
    gse_score: int | None


@dataclass(frozen=True, slots=True)
class ExtensionReadingPayload:
    cefr_level_id: int
    topic_id: int | None
    gse_vocabulary_id: str
    evp_word_sense_id: str | None
    source_type: str
    gse_score: int | None


@dataclass(slots=True)
class PopulationResult:
    units: list[UnitPayload] = field(default_factory=list)
    lessons: list[LessonPayload] = field(default_factory=list)
    lesson_vocab: list[LessonVocabPayload] = field(default_factory=list)
    lesson_grammar: list[LessonGrammarPayload] = field(default_factory=list)
    vocab_pool: list[VocabPoolPayload] = field(default_factory=list)
    extension_reading: list[ExtensionReadingPayload] = field(default_factory=list)
    merged_units: int = 0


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
        item = VocabularyItem(
            sense_id=str(gse_id),
            word=word,
            primary_topic=p_topic,
            gse=gse,
            sub_level=sub_level,
        )
        by_level.setdefault(parent, []).append(item)

    return by_level


def load_grammar(conn: Connection) -> dict[str, list[GrammarItem]]:
    cur = conn.cursor()
    cur.execute(_SQL_LOAD_GRAMMAR)
    rows: list[Any] = cur.fetchall()
    cur.close()

    by_level: dict[str, list[GrammarItem]] = {lv: [] for lv in CEFR_LEVELS}

    for row in rows:
        grammar_id, _topic, raw_cefr, gse = row
        sub_level = normalize_cefr(raw_cefr)
        if sub_level is None:
            continue
        parent = cefr_to_parent(sub_level)
        if parent is None:
            continue
        item = GrammarItem(grammar_id=str(grammar_id), gse=gse)
        by_level.setdefault(parent, []).append(item)

    return by_level


def load_egp_grammar(conn: Connection) -> dict[str, list[GrammarItem]]:
    cur = conn.cursor()
    cur.execute(_SQL_LOAD_EGP_GRAMMAR)
    rows: list[Any] = cur.fetchall()
    cur.close()

    by_level: dict[str, list[GrammarItem]] = {lv: [] for lv in CEFR_LEVELS}

    for row in rows:
        grammar_id, super_cat, sub_cat, raw_cefr, can_do, gw, ex = row
        sub_level = normalize_cefr(raw_cefr)
        if sub_level is None:
            continue
        parent = cefr_to_parent(sub_level)
        if parent is None:
            continue
        item = GrammarItem(
            grammar_id=str(grammar_id),
            super_category=super_cat,
            sub_category=sub_cat,
            cefr_level=raw_cefr,
            can_do_statement=can_do,
            guideword=gw,
            example=ex,
            gse=None,
        )
        by_level.setdefault(parent, []).append(item)

    return by_level


def load_cefr_level_ids(conn: Connection) -> dict[str, int]:
    cur = conn.cursor()
    cur.execute(_SQL_LOAD_CEFR_LEVELS)
    rows: list[Any] = cur.fetchall()
    cur.close()
    return {code: lvl_id for lvl_id, code in rows}


def load_topic_ids(conn: Connection) -> dict[str, int]:
    cur = conn.cursor()
    cur.execute(_SQL_LOAD_TOPICS)
    rows: list[Any] = cur.fetchall()
    cur.close()
    return {name.strip().lower(): topic_id for topic_id, name in rows}


def build_payloads(
    vocabulary_by_level: dict[str, list[VocabularyItem]],
    grammar_by_level: dict[str, list[GrammarItem]],
    cefr_level_ids: dict[str, int],
    topic_name_to_id: dict[str, int],
) -> PopulationResult:
    deduplicator = Deduplicator()
    planner = LevelPlanner(deduplicator=deduplicator)
    unit_builder = UnitBuilder(deduplicator=deduplicator)
    lesson_builder = LessonBuilder()

    result = PopulationResult()

    for level_code in CEFR_LEVELS:
        level_db_id = cefr_level_ids.get(level_code)
        if level_db_id is None:
            logger.warning("CEFR level %s not found in DB — skipping", level_code)
            continue

        vocab_items = vocabulary_by_level.get(level_code, [])
        grammar_items = grammar_by_level.get(level_code, [])

        if not vocab_items:
            logger.info("Level %s: no vocabulary — skipping", level_code)
            continue

        # Ensure at least one grammar item per level (algorithm requirement)
        if not grammar_items:
            logger.warning(
                "Level %s: no grammar items — creating placeholder", level_code
            )
            grammar_items = [GrammarItem(grammar_id="placeholder", gse=None)]

        # --- Build grammar groups via grammar tree builder ---
        grammar_groups = build_grammar_tree(grammar_items)

        level_plan = planner.plan_level(
            level_code=level_code,
            vocabulary_items=vocab_items,
            grammar_items=grammar_items,
            grammar_group_count=len(grammar_groups),
        )

        # --- Build units using grammar groups (new API) ---
        unit_plans: list[UnitPlan] = unit_builder.build_units(
            level_code=level_code,
            grammar_groups=grammar_groups,
            vocabulary_items=list(level_plan.core_vocabulary),
        )

        for unit_idx, unit_plan in enumerate(unit_plans):
            topic_db_id = (
                topic_name_to_id.get(unit_plan.topic.strip().lower())
                if unit_plan.topic
                else None
            )
            unit_uuid = str(uuid.uuid4())

            result.units.append(
                UnitPayload(
                    id=unit_uuid,
                    cefr_level_id=level_db_id,
                    topic_id=topic_db_id,
                    title=unit_plan.title,
                    description=None,
                    sort_order=unit_idx + 1,
                    sub_level_code=unit_plan.sub_level,
                    gse_learning_objective_id=unit_plan.learning_objective_id,
                    grammar_super_category=unit_plan.grammar_category or None,
                    grammar_sub_category=unit_plan.grammar_sub_category or None,
                )
            )

            # Grammar comes directly from unit_plan.grammar_items
            unit_grammar = list(unit_plan.grammar_items)
            if not unit_grammar:
                unit_grammar = [GrammarItem(grammar_id="placeholder", gse=None)]

            lesson_result = lesson_builder.build_lessons(
                unit_code=unit_plan.unit_code,
                vocabulary_items=list(unit_plan.vocabulary),
                grammar_items=unit_grammar,
            )

            for lesson_plan in lesson_result.lessons:
                lesson_uuid = str(uuid.uuid4())
                lesson_topic_id = (
                    topic_name_to_id.get(lesson_plan.topic.strip().lower())
                    if lesson_plan.topic
                    else None
                )
                result.lessons.append(
                    LessonPayload(
                        id=lesson_uuid,
                        unit_id=unit_uuid,
                        title=f"{unit_plan.title} — Lesson {lesson_plan.sort_order}",
                        description=None,
                        sort_order=lesson_plan.sort_order,
                        lesson_type=lesson_plan.lesson_type,
                        topic_id=lesson_topic_id,
                    )
                )

                _append_lesson_vocab(result, lesson_uuid, lesson_plan)
                _append_lesson_grammar(result, lesson_uuid, lesson_plan)

            # Lesson-level supplementary vocab → extension_reading
            for sup_item in lesson_result.supplementary_vocabulary:
                result.extension_reading.append(
                    ExtensionReadingPayload(
                        cefr_level_id=level_db_id,
                        topic_id=topic_db_id,
                        gse_vocabulary_id=sup_item.sense_id,
                        evp_word_sense_id=None,
                        source_type="extension_reading",
                        gse_score=sup_item.gse,
                    )
                )

        # Level-plan supplementary vocab → extension_reading
        for sup_item in level_plan.supplementary_vocabulary:
            p_topic_name = (sup_item.primary_topic or "").strip().lower()
            sup_topic_id = topic_name_to_id.get(p_topic_name)
            result.extension_reading.append(
                ExtensionReadingPayload(
                    cefr_level_id=level_db_id,
                    topic_id=sup_topic_id,
                    gse_vocabulary_id=sup_item.sense_id,
                    evp_word_sense_id=None,
                    source_type="extension_reading",
                    gse_score=sup_item.gse,
                )
            )

    return result


def _append_lesson_vocab(
    result: PopulationResult,
    lesson_uuid: str,
    lesson_plan: LessonPlan,
) -> None:
    for order, vocab in enumerate(lesson_plan.vocabulary, start=1):
        result.lesson_vocab.append(
            LessonVocabPayload(
                lesson_id=lesson_uuid,
                gse_vocabulary_id=vocab.sense_id,
                sort_order=order,
                is_new=True,
            )
        )


def _append_lesson_grammar(
    result: PopulationResult,
    lesson_uuid: str,
    lesson_plan: LessonPlan,
) -> None:
    for order, grammar in enumerate(lesson_plan.grammar, start=1):
        result.lesson_grammar.append(
            LessonGrammarPayload(
                lesson_id=lesson_uuid,
                egp_grammar_item_id=grammar.grammar_id,
                sort_order=order,
                is_new=True,
            )
        )


_SQL_INSERT_UNIT = """
INSERT INTO units (cefr_level_id, topic_id, title, description,
                   sort_order, sub_level_code, gse_learning_objective_id,
                   grammar_super_category, grammar_sub_category)
VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
RETURNING id;
"""

_SQL_INSERT_LESSON = """
INSERT INTO lessons (unit_id, title, description, sort_order, lesson_type, topic_id)
VALUES (%s, %s, %s, %s, %s, %s)
RETURNING id;
"""

_SQL_INSERT_LESSON_VOCAB = """
INSERT INTO lesson_vocabulary (lesson_id, gse_vocabulary_id, sort_order, is_new)
VALUES (%s, %s, %s, %s)
ON CONFLICT DO NOTHING;
"""

_SQL_INSERT_LESSON_GRAMMAR = """
INSERT INTO lesson_grammar (lesson_id, egp_grammar_item_id, sort_order, is_new)
VALUES (%s, %s, %s, %s)
ON CONFLICT DO NOTHING;
"""

_SQL_INSERT_VOCAB_POOL = """
INSERT INTO vocabulary_pool (cefr_level_id, topic_id, gse_vocabulary_id,
                             pool_type, gse_score)
VALUES (%s, %s, %s, %s, %s)
ON CONFLICT DO NOTHING;
"""

_SQL_INSERT_EXTENSION_READING = """
INSERT INTO extension_reading (cefr_level_id, topic_id, gse_vocabulary_id,
                               evp_word_sense_id, source_type, gse_score)
VALUES %s
ON CONFLICT DO NOTHING;
"""


def write_payloads(conn: Connection, result: PopulationResult) -> None:
    """Only call when the user has explicitly approved writes via --apply.

    Uses RETURNING id to map UUID placeholders → DB-assigned serial integers.
    Commits once at the end; rolls back on any error.
    """

    cur = conn.cursor()
    try:
        # Map UUID placeholder → DB integer id for units
        unit_uuid_to_db_id: dict[str, int] = {}
        for u in result.units:
            cur.execute(
                _SQL_INSERT_UNIT,
                (
                    u.cefr_level_id,
                    u.topic_id,
                    u.title,
                    u.description,
                    u.sort_order,
                    u.sub_level_code,
                    u.gse_learning_objective_id,
                    u.grammar_super_category,
                    u.grammar_sub_category,
                ),
            )
            row = cur.fetchone()
            if row:
                unit_uuid_to_db_id[u.id] = row[0]

        # Map UUID placeholder → DB integer id for lessons
        lesson_uuid_to_db_id: dict[str, int] = {}
        for les in result.lessons:
            db_unit_id = unit_uuid_to_db_id.get(les.unit_id)
            if db_unit_id is None:
                logger.warning(
                    "Lesson %s references unknown unit %s — skipping",
                    les.title,
                    les.unit_id,
                )
                continue
            cur.execute(
                _SQL_INSERT_LESSON,
                (
                    db_unit_id,
                    les.title,
                    les.description,
                    les.sort_order,
                    les.lesson_type,
                    les.topic_id,
                ),
            )
            row = cur.fetchone()
            if row:
                lesson_uuid_to_db_id[les.id] = row[0]

        lesson_vocab_rows = []
        for lv in result.lesson_vocab:
            db_lesson_id = lesson_uuid_to_db_id.get(lv.lesson_id)
            if db_lesson_id is None:
                continue
            lesson_vocab_rows.append(
                (db_lesson_id, lv.gse_vocabulary_id, lv.sort_order, lv.is_new)
            )
        if lesson_vocab_rows:
            execute_values(
                cur,
                "INSERT INTO lesson_vocabulary (lesson_id, gse_vocabulary_id, sort_order, is_new) VALUES %s ON CONFLICT DO NOTHING",
                lesson_vocab_rows,
                page_size=500,
            )

        lesson_grammar_rows = []
        for lg in result.lesson_grammar:
            db_lesson_id = lesson_uuid_to_db_id.get(lg.lesson_id)
            if db_lesson_id is None:
                continue
            grammar_id = lg.egp_grammar_item_id
            try:
                uuid.UUID(grammar_id)
            except (ValueError, AttributeError):
                grammar_id = None
            lesson_grammar_rows.append(
                (db_lesson_id, grammar_id, lg.sort_order, lg.is_new)
            )
        if lesson_grammar_rows:
            execute_values(
                cur,
                "INSERT INTO lesson_grammar (lesson_id, egp_grammar_item_id, sort_order, is_new) VALUES %s ON CONFLICT DO NOTHING",
                lesson_grammar_rows,
                page_size=500,
            )

        if result.vocab_pool:
            vocab_pool_rows = [
                (
                    vp.cefr_level_id,
                    vp.topic_id,
                    vp.gse_vocabulary_id,
                    vp.pool_type,
                    vp.gse_score,
                )
                for vp in result.vocab_pool
            ]
            execute_values(
                cur,
                "INSERT INTO vocabulary_pool (cefr_level_id, topic_id, gse_vocabulary_id, pool_type, gse_score) VALUES %s ON CONFLICT DO NOTHING",
                vocab_pool_rows,
                page_size=500,
            )
            logger.info(
                "Inserted %d vocabulary_pool rows (batch)", len(vocab_pool_rows)
            )

        if result.extension_reading:
            ext_reading_rows = [
                (
                    er.cefr_level_id,
                    er.topic_id,
                    er.gse_vocabulary_id,
                    er.evp_word_sense_id,
                    er.source_type,
                    er.gse_score,
                )
                for er in result.extension_reading
            ]
            execute_values(
                cur,
                "INSERT INTO extension_reading (cefr_level_id, topic_id, gse_vocabulary_id, evp_word_sense_id, source_type, gse_score) VALUES %s ON CONFLICT DO NOTHING",
                ext_reading_rows,
                page_size=500,
            )
            logger.info(
                "Inserted %d extension_reading rows (batch)", len(ext_reading_rows)
            )

        conn.commit()
        logger.info("All payloads committed successfully.")
    except Exception:
        conn.rollback()
        logger.exception("Write failed — rolled back.")
        raise
    finally:
        cur.close()


def print_summary(result: PopulationResult) -> None:
    print("\n========== Population Summary ==========")
    print(f"  Units:             {len(result.units)}")
    print(f"  Merged units:      {result.merged_units}")
    print(f"  Lessons:           {len(result.lessons)}")
    print(f"  Lesson-Vocab:      {len(result.lesson_vocab)}")
    print(f"  Lesson-Grammar:    {len(result.lesson_grammar)}")
    print(f"  Vocab Pool:        {len(result.vocab_pool)}")
    print(f"  Extension Reading: {len(result.extension_reading)}")

    level_units: dict[int, int] = {}
    for u in result.units:
        level_units[u.cefr_level_id] = level_units.get(u.cefr_level_id, 0) + 1

    unit_id_to_level: dict[str, int] = {u.id: u.cefr_level_id for u in result.units}
    level_lessons: dict[int, int] = {}
    for les in result.lessons:
        lvl = unit_id_to_level.get(les.unit_id, -1)
        level_lessons[lvl] = level_lessons.get(lvl, 0) + 1

    print("\n  Per-level breakdown:")
    for cefr_id in sorted(set(level_units.keys()) | set(level_lessons.keys())):
        u_count = level_units.get(cefr_id, 0)
        l_count = level_lessons.get(cefr_id, 0)
        print(f"    Level DB-ID {cefr_id}: {u_count} units, {l_count} lessons")

    print("=========================================\n")


def run(*, apply: bool = False) -> PopulationResult:
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    )

    logger.info("Starting population run (apply=%s)", apply)

    conn: Connection | None = None
    try:
        conn = get_connection()
        logger.info("Connected to database.")

        logger.info("Loading vocabulary from v_clean_gse_vocabulary …")
        vocab_by_level = load_vocabulary(conn)

        logger.info("Loading EGP grammar from egp_grammar_items …")
        grammar_by_level = load_egp_grammar(conn)

        logger.info("Loading CEFR level IDs …")
        cefr_level_ids = load_cefr_level_ids(conn)

        logger.info("Loading topic IDs …")
        topic_ids = load_topic_ids(conn)

        total_vocab = sum(len(v) for v in vocab_by_level.values())
        total_grammar = sum(len(g) for g in grammar_by_level.values())
        logger.info(
            "Loaded %d vocab items, %d grammar items, %d CEFR levels, %d topics",
            total_vocab,
            total_grammar,
            len(cefr_level_ids),
            len(topic_ids),
        )

        logger.info("Building payloads …")
        result = build_payloads(
            vocabulary_by_level=vocab_by_level,
            grammar_by_level=grammar_by_level,
            cefr_level_ids=cefr_level_ids,
            topic_name_to_id=topic_ids,
        )

        print_summary(result)
        logger.info(
            "End-of-run: %d merged units from sparse topic consolidation",
            result.merged_units,
        )

        if apply:
            logger.info("--apply flag set — writing payloads to database …")
            write_payloads(conn, result)
            logger.info("Database writes complete.")
        else:
            logger.info("Dry-run mode (default). Pass --apply to write to database.")

        return result

    finally:
        close_connection(conn)


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Populate course structure tables from clean GSE/EVP/EGP data.",
    )
    group = parser.add_mutually_exclusive_group()
    _ = group.add_argument(
        "--apply",
        action="store_true",
        default=False,
        help="Actually write to the database. Default is dry-run (read-only).",
    )
    _ = group.add_argument(
        "--dry-run",
        action="store_true",
        default=False,
        help="Read-only mode (default). No database writes.",
    )
    args = parser.parse_args()
    _ = run(apply=args.apply)


if __name__ == "__main__":
    main()
