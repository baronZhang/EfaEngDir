"""Generate lesson_summaries rows for new lesson types (practice, task, assessment, project).

Inserts bilingual (EN+CN) summary rows for lessons that do NOT yet have a
corresponding lesson_summaries row.  Preserves all existing rows (learning,
review summaries are untouched).

Templates per lesson_type:
  practice  – unit-level: drills & exercises on the unit's grammar
  task      – unit-level: productive communicative task using unit grammar + vocab
  assessment – module-level: integrated evaluation across all module units
  project    – module-level: creative/real-world project applying module skills

Idempotent: uses LEFT JOIN ... WHERE ls.id IS NULL to skip already-summarised lessons.
Transaction-safe: all inserts in a single transaction; rollback on any error.

Usage:
  python -m src.population.generate_new_lesson_summaries             # dry-run
  python -m src.population.generate_new_lesson_summaries --apply     # write
"""

from __future__ import annotations

import argparse
import logging
import os
from typing import Any

import psycopg2

logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# SQL: INSERT missing summaries for practice & task (unit-level)
# ---------------------------------------------------------------------------

_SQL_INSERT_PRACTICE = """
INSERT INTO lesson_summaries (
    lesson_id, lesson_type,
    can_do_en, can_do_cn,
    grammar_focus_en, grammar_focus_cn,
    key_vocabulary,
    scenario_en, scenario_cn,
    expected_output_en, expected_output_cn
)
SELECT
    l.id,
    'practice',

    -- can_do_en
    'I can practise and drill the grammar patterns from '''
        || u.title || ''' through guided exercises in the '
        || m.name_en || ' module (' || cl.name || ' level).',

    -- can_do_cn
    '我能通过引导练习，操练「' || u.title || '」单元在「'
        || m.name_cn || '」模块（' || cl.name || '级别）中的语法结构。',

    -- grammar_focus_en: aggregate learning-lesson grammar sub-categories
    'Practice focus: drill these grammar patterns - '
        || COALESCE(
            (SELECT STRING_AGG(DISTINCT
                REPLACE(ls2.grammar_focus_en, 'Grammar focus: ', ''),
                '; ')
             FROM lesson_summaries ls2
             JOIN lessons l2 ON l2.id = ls2.lesson_id
             WHERE l2.unit_id = l.unit_id AND l2.lesson_type = 'learning'),
            u.title
        ) || '.',

    -- grammar_focus_cn
    '练习重点：操练以下语法结构：'
        || COALESCE(
            (SELECT STRING_AGG(DISTINCT
                REPLACE(ls2.grammar_focus_cn, '语法重点：', ''),
                '；')
             FROM lesson_summaries ls2
             JOIN lessons l2 ON l2.id = ls2.lesson_id
             WHERE l2.unit_id = l.unit_id AND l2.lesson_type = 'learning'),
            u.title
        ),

    -- key_vocabulary: union of unit's learning lesson vocab
    COALESCE(
        (SELECT STRING_AGG(DISTINCT word, ', ' ORDER BY word)
         FROM (
             SELECT UNNEST(STRING_TO_ARRAY(ls2.key_vocabulary, ', ')) AS word
             FROM lesson_summaries ls2
             JOIN lessons l2 ON l2.id = ls2.lesson_id
             WHERE l2.unit_id = l.unit_id AND l2.lesson_type = 'learning'
               AND ls2.key_vocabulary IS NOT NULL
         ) sub),
        ''),

    -- scenario_en
    'Scenario: Complete focused grammar drills and controlled exercises'
        || ' on ' || u.title || ' patterns from the '
        || m.name_en || ' module in the ' || cl.name || ' pathway.',

    -- scenario_cn
    '情境：在' || cl.name || '路径的「' || m.name_cn
        || '」模块中，完成关于「' || u.title || '」的专项语法操练。',

    -- expected_output_en
    'Expected output: accurate completion of grammar exercises'
        || ' demonstrating control of ' || u.title
        || ' patterns with unit vocabulary.',

    -- expected_output_cn
    '预期产出：准确完成语法练习，展示对「' || u.title || '」语法结构的掌握，并运用本单元词汇。'

FROM lessons l
JOIN units u ON u.id = l.unit_id
JOIN modules m ON m.id = u.module_id
JOIN cefr_levels cl ON cl.id = m.cefr_level_id
LEFT JOIN lesson_summaries ls ON ls.lesson_id = l.id
WHERE l.lesson_type = 'practice'
  AND ls.id IS NULL;
"""

_SQL_INSERT_TASK = """
INSERT INTO lesson_summaries (
    lesson_id, lesson_type,
    can_do_en, can_do_cn,
    grammar_focus_en, grammar_focus_cn,
    key_vocabulary,
    scenario_en, scenario_cn,
    expected_output_en, expected_output_cn
)
SELECT
    l.id,
    'task',

    -- can_do_en
    'I can complete a communicative task using '
        || u.title || ' grammar and vocabulary in a real-world context'
        || ' within the ' || m.name_en || ' module (' || cl.name || ' level).',

    -- can_do_cn
    '我能在「' || m.name_cn || '」模块（' || cl.name
        || '级别）的真实语境中，运用「' || u.title || '」的语法和词汇完成交际任务。',

    -- grammar_focus_en
    'Task application: use these grammar patterns in context - '
        || COALESCE(
            (SELECT STRING_AGG(DISTINCT
                REPLACE(ls2.grammar_focus_en, 'Grammar focus: ', ''),
                '; ')
             FROM lesson_summaries ls2
             JOIN lessons l2 ON l2.id = ls2.lesson_id
             WHERE l2.unit_id = l.unit_id AND l2.lesson_type = 'learning'),
            u.title
        ) || '.',

    -- grammar_focus_cn
    '任务应用：在语境中运用以下语法结构：'
        || COALESCE(
            (SELECT STRING_AGG(DISTINCT
                REPLACE(ls2.grammar_focus_cn, '语法重点：', ''),
                '；')
             FROM lesson_summaries ls2
             JOIN lessons l2 ON l2.id = ls2.lesson_id
             WHERE l2.unit_id = l.unit_id AND l2.lesson_type = 'learning'),
            u.title
        ),

    -- key_vocabulary
    COALESCE(
        (SELECT STRING_AGG(DISTINCT word, ', ' ORDER BY word)
         FROM (
             SELECT UNNEST(STRING_TO_ARRAY(ls2.key_vocabulary, ', ')) AS word
             FROM lesson_summaries ls2
             JOIN lessons l2 ON l2.id = ls2.lesson_id
             WHERE l2.unit_id = l.unit_id AND l2.lesson_type = 'learning'
               AND ls2.key_vocabulary IS NOT NULL
         ) sub),
        ''),

    -- scenario_en
    'Scenario: Complete a meaningful communicative task'
        || ' that requires applying ' || u.title
        || ' grammar and key vocabulary in a ' || m.name_en
        || ' context at the ' || cl.name || ' level.',

    -- scenario_cn
    '情境：在' || cl.name || '级别的「' || m.name_cn
        || '」语境中，完成一项需要运用「' || u.title || '」语法和核心词汇的交际任务。',

    -- expected_output_en
    'Expected output: a coherent spoken or written response'
        || ' that integrates ' || u.title
        || ' grammar with key vocabulary to achieve a communicative goal.',

    -- expected_output_cn
    '预期产出：完成一段连贯的口头或书面表达，综合运用「' || u.title || '」语法和核心词汇达成交际目标。'

FROM lessons l
JOIN units u ON u.id = l.unit_id
JOIN modules m ON m.id = u.module_id
JOIN cefr_levels cl ON cl.id = m.cefr_level_id
LEFT JOIN lesson_summaries ls ON ls.lesson_id = l.id
WHERE l.lesson_type = 'task'
  AND ls.id IS NULL;
"""

# ---------------------------------------------------------------------------
# SQL: INSERT missing summaries for assessment & project (module-level)
# ---------------------------------------------------------------------------

_SQL_INSERT_ASSESSMENT = """
INSERT INTO lesson_summaries (
    lesson_id, lesson_type,
    can_do_en, can_do_cn,
    grammar_focus_en, grammar_focus_cn,
    key_vocabulary,
    scenario_en, scenario_cn,
    expected_output_en, expected_output_cn
)
SELECT
    l.id,
    'assessment',

    -- can_do_en
    'I can demonstrate integrated mastery of grammar and vocabulary'
        || ' from all units in the ' || m.name_en
        || ' module at the ' || cl.name || ' level.',

    -- can_do_cn
    '我能综合展示在' || cl.name || '级别「' || m.name_cn
        || '」模块所有单元中所学语法和词汇的掌握情况。',

    -- grammar_focus_en: aggregate all grammar sub-cats across the module
    'Assessment scope: evaluate mastery of - '
        || COALESCE(
            (SELECT STRING_AGG(DISTINCT
                REPLACE(ls2.grammar_focus_en, 'Grammar focus: ', ''),
                '; ')
             FROM lesson_summaries ls2
             JOIN lessons l2 ON l2.id = ls2.lesson_id
             JOIN units u2 ON u2.id = l2.unit_id
             WHERE u2.module_id = m.id AND l2.lesson_type = 'learning'),
            m.name_en
        ) || '.',

    -- grammar_focus_cn
    '评估范围：检测以下语法掌握情况：'
        || COALESCE(
            (SELECT STRING_AGG(DISTINCT
                REPLACE(ls2.grammar_focus_cn, '语法重点：', ''),
                '；')
             FROM lesson_summaries ls2
             JOIN lessons l2 ON l2.id = ls2.lesson_id
             JOIN units u2 ON u2.id = l2.unit_id
             WHERE u2.module_id = m.id AND l2.lesson_type = 'learning'),
            m.name_cn
        ),

    -- key_vocabulary: union across module's learning lessons
    COALESCE(
        (SELECT STRING_AGG(DISTINCT word, ', ' ORDER BY word)
         FROM (
             SELECT UNNEST(STRING_TO_ARRAY(ls2.key_vocabulary, ', ')) AS word
             FROM lesson_summaries ls2
             JOIN lessons l2 ON l2.id = ls2.lesson_id
             JOIN units u2 ON u2.id = l2.unit_id
             WHERE u2.module_id = m.id AND l2.lesson_type = 'learning'
               AND ls2.key_vocabulary IS NOT NULL
         ) sub),
        ''),

    -- scenario_en
    'Scenario: Complete a formal assessment covering all grammar patterns'
        || ' and vocabulary from the ' || m.name_en
        || ' module in the ' || cl.name || ' pathway.',

    -- scenario_cn
    '情境：在' || cl.name || '路径中，完成涵盖「' || m.name_cn
        || '」模块所有语法和词汇的正式评估。',

    -- expected_output_en
    'Expected output: demonstrate accurate and integrated use of module'
        || ' grammar patterns and vocabulary across varied question types.',

    -- expected_output_cn
    '预期产出：在不同题型中准确、综合地运用本模块语法和词汇。'

FROM lessons l
JOIN units u ON u.id = l.unit_id
JOIN modules m ON m.id = u.module_id
JOIN cefr_levels cl ON cl.id = m.cefr_level_id
LEFT JOIN lesson_summaries ls ON ls.lesson_id = l.id
WHERE l.lesson_type = 'assessment'
  AND ls.id IS NULL;
"""

_SQL_INSERT_PROJECT = """
INSERT INTO lesson_summaries (
    lesson_id, lesson_type,
    can_do_en, can_do_cn,
    grammar_focus_en, grammar_focus_cn,
    key_vocabulary,
    scenario_en, scenario_cn,
    expected_output_en, expected_output_cn
)
SELECT
    l.id,
    'project',

    -- can_do_en
    'I can apply the grammar and vocabulary from the '
        || m.name_en || ' module to complete a creative,'
        || ' real-world project at the ' || cl.name || ' level.',

    -- can_do_cn
    '我能运用「' || m.name_cn || '」模块的语法和词汇，在' || cl.name
        || '级别完成一项创意实践项目。',

    -- grammar_focus_en
    'Project application: integrate these grammar patterns creatively - '
        || COALESCE(
            (SELECT STRING_AGG(DISTINCT
                REPLACE(ls2.grammar_focus_en, 'Grammar focus: ', ''),
                '; ')
             FROM lesson_summaries ls2
             JOIN lessons l2 ON l2.id = ls2.lesson_id
             JOIN units u2 ON u2.id = l2.unit_id
             WHERE u2.module_id = m.id AND l2.lesson_type = 'learning'),
            m.name_en
        ) || '.',

    -- grammar_focus_cn
    '项目应用：创造性地整合以下语法结构：'
        || COALESCE(
            (SELECT STRING_AGG(DISTINCT
                REPLACE(ls2.grammar_focus_cn, '语法重点：', ''),
                '；')
             FROM lesson_summaries ls2
             JOIN lessons l2 ON l2.id = ls2.lesson_id
             JOIN units u2 ON u2.id = l2.unit_id
             WHERE u2.module_id = m.id AND l2.lesson_type = 'learning'),
            m.name_cn
        ),

    -- key_vocabulary
    COALESCE(
        (SELECT STRING_AGG(DISTINCT word, ', ' ORDER BY word)
         FROM (
             SELECT UNNEST(STRING_TO_ARRAY(ls2.key_vocabulary, ', ')) AS word
             FROM lesson_summaries ls2
             JOIN lessons l2 ON l2.id = ls2.lesson_id
             JOIN units u2 ON u2.id = l2.unit_id
             WHERE u2.module_id = m.id AND l2.lesson_type = 'learning'
               AND ls2.key_vocabulary IS NOT NULL
         ) sub),
        ''),

    -- scenario_en
    'Scenario: Design and complete a real-world project'
        || ' that showcases integrated use of grammar and vocabulary'
        || ' from the ' || m.name_en
        || ' module at the ' || cl.name || ' level.',

    -- scenario_cn
    '情境：设计并完成一项实际项目，综合展示在' || cl.name
        || '级别「' || m.name_cn || '」模块中所学的语法和词汇。',

    -- expected_output_en
    'Expected output: a creative, extended piece of work (written, spoken,'
        || ' or multimedia) that integrates module grammar and vocabulary'
        || ' in a meaningful, real-world application.',

    -- expected_output_cn
    '预期产出：完成一项创意性的拓展作品（书面、口头或多媒体），在真实语境中综合运用本模块语法和词汇。'

FROM lessons l
JOIN units u ON u.id = l.unit_id
JOIN modules m ON m.id = u.module_id
JOIN cefr_levels cl ON cl.id = m.cefr_level_id
LEFT JOIN lesson_summaries ls ON ls.lesson_id = l.id
WHERE l.lesson_type = 'project'
  AND ls.id IS NULL;
"""

# ---------------------------------------------------------------------------
# Verification SQL
# ---------------------------------------------------------------------------

_SQL_VERIFY_COUNTS = """
SELECT
    l.lesson_type,
    COUNT(l.id) AS lesson_ct,
    COUNT(ls.id) AS summary_ct,
    COUNT(l.id) - COUNT(ls.id) AS missing_ct
FROM lessons l
LEFT JOIN lesson_summaries ls ON ls.lesson_id = l.id
GROUP BY l.lesson_type
ORDER BY l.lesson_type;
"""

_SQL_VERIFY_NO_MISSING = """
SELECT l.id, l.lesson_type, l.title
FROM lessons l
LEFT JOIN lesson_summaries ls ON ls.lesson_id = l.id
WHERE ls.id IS NULL
LIMIT 10;
"""

_SQL_VERIFY_SAMPLE_NEW = """
SELECT ls.lesson_type, ls.can_do_en, ls.can_do_cn, ls.grammar_focus_en
FROM lesson_summaries ls
WHERE ls.lesson_type IN ('practice', 'task', 'assessment', 'project')
ORDER BY ls.lesson_type, ls.id
LIMIT 8;
"""

_SQL_DRY_RUN_COUNTS = """
SELECT l.lesson_type, COUNT(*) AS will_insert
FROM lessons l
LEFT JOIN lesson_summaries ls ON ls.lesson_id = l.id
WHERE l.lesson_type IN ('practice', 'task', 'assessment', 'project')
  AND ls.id IS NULL
GROUP BY l.lesson_type
ORDER BY l.lesson_type;
"""


# ---------------------------------------------------------------------------
# DB connection
# ---------------------------------------------------------------------------


def get_db_connection() -> Any:
    return psycopg2.connect(
        host=os.getenv("DB_HOST", "111.229.142.51"),
        port=os.getenv("DB_PORT", "5432"),
        database=os.getenv("DB_NAME", "efa_dev_db"),
        user=os.getenv("DB_USER", "myuser"),
        password=os.getenv("DB_PASSWORD", "12345678zWD.."),
    )


# ---------------------------------------------------------------------------
# Core logic
# ---------------------------------------------------------------------------


def dry_run(conn: Any) -> None:
    """Show how many rows would be inserted per lesson_type."""
    with conn.cursor() as cur:
        cur.execute(_SQL_DRY_RUN_COUNTS)
        rows = cur.fetchall()

    print("\n" + "=" * 55)
    print("  LESSON SUMMARIES — DRY RUN")
    print("=" * 55)

    total = 0
    for lesson_type, count in rows:
        print(f"  {lesson_type:15s}: {count} summaries to insert")
        total += count

    print(f"  {'TOTAL':15s}: {total}")
    print("=" * 55 + "\n")

    if total == 0:
        print("  Nothing to insert — all lessons already have summaries.")


def apply_inserts(conn: Any) -> int:
    """Insert all missing summaries in a single transaction. Returns total inserted."""
    total = 0
    with conn.cursor() as cur:
        for label, sql in [
            ("practice", _SQL_INSERT_PRACTICE),
            ("task", _SQL_INSERT_TASK),
            ("assessment", _SQL_INSERT_ASSESSMENT),
            ("project", _SQL_INSERT_PROJECT),
        ]:
            cur.execute(sql)
            ct = cur.rowcount
            logger.info("Inserted %d %s summaries.", ct, label)
            total += ct

    conn.commit()
    logger.info("Committed %d total new lesson_summaries rows.", total)
    return total


def verify(conn: Any) -> bool:
    """Run verification queries. Returns True if all checks pass."""
    ok = True
    with conn.cursor() as cur:
        # 1. Counts per lesson_type
        cur.execute(_SQL_VERIFY_COUNTS)
        rows = cur.fetchall()
        print("\n" + "=" * 60)
        print("  VERIFICATION: lessons vs lesson_summaries")
        print("=" * 60)
        print(f"  {'type':15s} {'lessons':>8s} {'summaries':>10s} {'missing':>8s}")
        print("  " + "-" * 45)
        for lesson_type, lesson_ct, summary_ct, missing_ct in rows:
            flag = " OK" if missing_ct == 0 else " FAIL"
            print(
                f"  {lesson_type:15s} {lesson_ct:8d} {summary_ct:10d} {missing_ct:8d}{flag}"
            )
            if missing_ct != 0:
                ok = False

        # 2. Any missing?
        cur.execute(_SQL_VERIFY_NO_MISSING)
        missing = cur.fetchall()
        if missing:
            print("\n  MISSING SUMMARIES (first 10):")
            for lid, ltype, title in missing:
                print(f"    lesson_id={lid}  type={ltype}  title={title}")
            ok = False
        else:
            print("\n  All lessons have corresponding summaries.")

        # 3. Sample EN/CN for new types
        cur.execute(_SQL_VERIFY_SAMPLE_NEW)
        samples = cur.fetchall()
        if samples:
            print("\n  SAMPLE NEW SUMMARIES:")
            for ltype, can_do_en, can_do_cn, gf_en in samples:
                en_ok = bool(can_do_en and can_do_en.strip())
                cn_ok = bool(can_do_cn and can_do_cn.strip())
                gf_ok = bool(gf_en and gf_en.strip())
                status = "OK" if (en_ok and cn_ok and gf_ok) else "EMPTY"
                print(f"    [{status}] {ltype:12s}  EN={can_do_en[:60]}...")
                print(f"         {'':12s}  CN={can_do_cn[:40]}...")
        else:
            print("\n  No new lesson summaries found to sample.")

        print("=" * 60 + "\n")

    return ok


# ---------------------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------------------


def run(*, apply: bool = False) -> None:
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    )

    conn = get_db_connection()
    try:
        if apply:
            logger.info("Applying lesson_summaries inserts...")
            total = apply_inserts(conn)
            logger.info("Inserted %d rows. Running verification...", total)
            passed = verify(conn)
            if not passed:
                logger.warning("Verification found issues — review output above.")
            else:
                logger.info("All verification checks passed.")
        else:
            dry_run(conn)
            logger.info("Dry-run complete. Pass --apply to write to database.")
    except Exception:
        conn.rollback()
        logger.exception("Failed — rolled back.")
        raise
    finally:
        conn.close()


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Generate lesson_summaries for practice, task, assessment, and project lessons.",
    )
    mode = parser.add_mutually_exclusive_group()
    _ = mode.add_argument(
        "--apply",
        action="store_true",
        default=False,
        help="Write to database. Default is dry-run.",
    )
    _ = mode.add_argument(
        "--dry-run",
        action="store_true",
        default=False,
        help="Read-only mode (default).",
    )
    args = parser.parse_args()
    run(apply=args.apply)


if __name__ == "__main__":
    main()
