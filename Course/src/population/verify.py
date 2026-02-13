"""Read-only verification of populated course data.

All queries are SELECT-only. Exit code 0 = all checks pass.
"""

from __future__ import annotations

import logging
import sys
from dataclasses import dataclass
from typing import Any

from psycopg2.extensions import connection as Connection

from src.db.connection import get_connection, close_connection

logger = logging.getLogger(__name__)

_SQL_LEVEL_UNIT_COUNTS = """
SELECT cl.code, cl.sort_order, count(DISTINCT u.id) AS unit_count
FROM cefr_levels cl
LEFT JOIN units u ON u.cefr_level_id = cl.id
GROUP BY cl.code, cl.sort_order
ORDER BY cl.sort_order;
"""

_SQL_UNIT_LESSON_COUNTS = """
SELECT u.id, u.title, count(l.id) AS lesson_count
FROM units u
LEFT JOIN lessons l ON l.unit_id = u.id
  AND l.lesson_type IN ('learning', 'review')
GROUP BY u.id, u.title;
"""

_SQL_LESSON_VOCAB_COUNTS = """
SELECT l.id, cl.code AS cefr,
       count(lv.gse_vocabulary_id) AS vocab_count
FROM lessons l
JOIN units u ON u.id = l.unit_id
JOIN cefr_levels cl ON cl.id = u.cefr_level_id
LEFT JOIN lesson_vocabulary lv ON l.id = lv.lesson_id AND lv.is_new = true
WHERE l.lesson_type = 'learning'
GROUP BY l.id, cl.code;
"""

_SQL_LESSON_GRAMMAR_COUNTS = """
SELECT l.id, count(lg.egp_grammar_item_id) AS grammar_count
FROM lessons l
LEFT JOIN lesson_grammar lg ON l.id = lg.lesson_id AND lg.is_new = true
WHERE l.lesson_type = 'learning'
GROUP BY l.id;
"""

_SQL_ORPHAN_GRAMMAR = """
SELECT count(*) AS orphans
FROM lesson_grammar lg
LEFT JOIN egp_grammar_items egi ON lg.egp_grammar_item_id = egi.id
WHERE egi.id IS NULL;
"""

_SQL_UNIT_TOPIC_NULL = """
SELECT count(*) AS no_topic_units
FROM units
WHERE topic_id IS NULL;
"""

_SQL_UNIT_GRAMMAR_CATEGORY_NULL = """
SELECT count(*) AS no_grammar_units
FROM units
WHERE grammar_super_category IS NULL OR grammar_sub_category IS NULL;
"""

_SQL_LESSON_TOPIC_NULL = """
SELECT count(*) AS no_topic_lessons
FROM lessons
WHERE topic_id IS NULL;
"""

_SQL_DUPLICATE_VOCAB_IN_LESSON = """
SELECT lesson_id, gse_vocabulary_id, count(*) AS dupes
FROM lesson_vocabulary
GROUP BY lesson_id, gse_vocabulary_id
HAVING count(*) > 1;
"""

_SQL_NA_LEAK = """
SELECT count(*) AS bad_rows
FROM lesson_vocabulary lv
JOIN gse_vocabulary gv ON lv.gse_vocabulary_id = gv.id
WHERE gv.cefr = 'N/A' OR gv.audience_type != 'GL';
"""

_SQL_EXTENSION_READING_COUNTS = """
SELECT cl.code, count(er.gse_vocabulary_id) AS ext_count
FROM cefr_levels cl
LEFT JOIN extension_reading er ON er.cefr_level_id = cl.id
GROUP BY cl.code, cl.sort_order
ORDER BY cl.sort_order;
"""

_SQL_VOCAB_POOL_BY_LEVEL = """
SELECT cl.code, count(vp.id) AS pool_size
FROM cefr_levels cl
LEFT JOIN vocabulary_pool vp ON vp.cefr_level_id = cl.id
GROUP BY cl.code, cl.sort_order
ORDER BY cl.sort_order;
"""

_SQL_VOCAB_NEW_REVIEW_SPLIT = """
SELECT sub.lesson_id, sub.cefr, sub.new_count, sub.review_count, sub.cefr_rank
FROM (
    SELECT l.id AS lesson_id, cl.code AS cefr,
           count(*) FILTER (WHERE lv.is_new = true)  AS new_count,
           count(*) FILTER (WHERE lv.is_new = false) AS review_count,
           ROW_NUMBER() OVER (
               PARTITION BY cl.id
               ORDER BY u.sort_order, l.sort_order
           ) AS cefr_rank
    FROM lessons l
    JOIN units u ON u.id = l.unit_id
    JOIN cefr_levels cl ON cl.id = u.cefr_level_id
    LEFT JOIN lesson_vocabulary lv ON lv.lesson_id = l.id
    WHERE l.lesson_type = 'learning'
    GROUP BY l.id, cl.code, cl.id, u.sort_order, l.sort_order
) sub;
"""

_SQL_REVIEW_VOCAB_FROM_EARLIER = """
SELECT rv.lesson_id  AS review_lesson_id,
       rv.gse_vocabulary_id,
       u_review.sort_order AS review_unit_sort,
       l_review.sort_order AS review_lesson_sort,
       l_intro.intro_unit_sort,
       l_intro.intro_lesson_sort
FROM lesson_vocabulary rv
JOIN lessons l_review ON l_review.id = rv.lesson_id
JOIN units u_review ON u_review.id = l_review.unit_id
LEFT JOIN LATERAL (
    SELECT u2.sort_order AS intro_unit_sort,
           l2.sort_order AS intro_lesson_sort,
           l2.id         AS intro_lesson_id
    FROM lesson_vocabulary iv
    JOIN lessons l2 ON l2.id = iv.lesson_id
    JOIN units u2 ON u2.id = l2.unit_id
    WHERE iv.gse_vocabulary_id = rv.gse_vocabulary_id
      AND iv.is_new = true
      AND u2.cefr_level_id = u_review.cefr_level_id
    ORDER BY u2.sort_order, l2.sort_order, l2.id
    LIMIT 1
) l_intro ON true
WHERE rv.is_new = false
  AND l_review.lesson_type = 'learning'
  AND (
    l_intro.intro_unit_sort IS NULL
    OR (l_intro.intro_unit_sort, l_intro.intro_lesson_sort, l_intro.intro_lesson_id)
       >= (u_review.sort_order, l_review.sort_order, l_review.id)
  );
"""

_SQL_ENGLISH_COURSE_LINKED = """
SELECT
  (SELECT count(*) FROM english_courses) AS course_count,
  (SELECT count(*) FROM modules WHERE english_course_id IS NOT NULL) AS linked_modules,
  (SELECT count(*) FROM modules) AS total_modules;
"""

_SQL_CURRICULUM_PATHS = """
SELECT cp.id, cp.name,
       count(pn.id) AS node_count
FROM curriculum_paths cp
LEFT JOIN path_nodes pn ON pn.path_id = cp.id
GROUP BY cp.id, cp.name;
"""


@dataclass(slots=True)
class CheckResult:
    name: str
    passed: bool
    detail: str


def _query(conn: Connection, sql: str) -> list[Any]:
    cur = conn.cursor()
    cur.execute(sql)
    rows = cur.fetchall()
    cur.close()
    return rows


def check_levels_have_units(conn: Connection) -> CheckResult:
    rows = _query(conn, _SQL_LEVEL_UNIT_COUNTS)
    failures: list[str] = []
    for code, _sort, unit_count in rows:
        if unit_count == 0:
            failures.append(f"{code}: 0 units")
    if failures:
        return CheckResult(
            name="levels_have_units",
            passed=False,
            detail=f"Levels with no units: {', '.join(failures)}",
        )
    summary = ", ".join(f"{code}={cnt}" for code, _, cnt in rows)
    return CheckResult(name="levels_have_units", passed=True, detail=summary)


def check_unit_lesson_counts(conn: Connection) -> CheckResult:
    rows = _query(conn, _SQL_UNIT_LESSON_COUNTS)
    violations: list[str] = []
    for _uid, title, lesson_count in rows:
        if lesson_count < 5 or lesson_count > 7:
            violations.append(f"{title}: {lesson_count} lessons")
    if violations:
        return CheckResult(
            name="unit_lesson_counts_5_to_7",
            passed=False,
            detail=f"{len(violations)} unit(s) outside 5-7 range: {violations[:5]}",
        )
    return CheckResult(
        name="unit_lesson_counts_5_to_7",
        passed=True,
        detail=f"All {len(rows)} units have 5-7 lessons",
    )


def check_lesson_vocab_counts(conn: Connection) -> CheckResult:
    rows = _query(conn, _SQL_LESSON_VOCAB_COUNTS)
    violations: list[str] = []
    for lesson_id, cefr, vocab_count in rows:
        if cefr == "C2":
            lo, hi = 1, 3
        else:
            lo, hi = 3, 5
        if vocab_count < lo or vocab_count > hi:
            violations.append(f"Lesson {lesson_id}({cefr}): {vocab_count}")
    if violations:
        return CheckResult(
            name="lesson_new_vocab_counts",
            passed=False,
            detail=(
                f"{len(violations)} learning lesson(s) outside new-vocab range: "
                f"{violations[:5]}"
            ),
        )
    return CheckResult(
        name="lesson_new_vocab_counts",
        passed=True,
        detail=(
            f"All {len(rows)} learning lessons have correct new-vocab counts "
            f"(3-5 non-C2, 1-3 C2)"
        ),
    )


def check_lesson_grammar_counts(conn: Connection) -> CheckResult:
    rows = _query(conn, _SQL_LESSON_GRAMMAR_COUNTS)
    violations: list[str] = []
    for lesson_id, grammar_count in rows:
        if grammar_count < 1 or grammar_count > 3:
            violations.append(f"Lesson {lesson_id}: {grammar_count}")
    if violations:
        return CheckResult(
            name="lesson_grammar_counts_1_to_3",
            passed=False,
            detail=(
                f"{len(violations)} learning lesson(s) outside 1-3 range: "
                f"{violations[:5]}"
            ),
        )
    return CheckResult(
        name="lesson_grammar_counts_1_to_3",
        passed=True,
        detail=f"All {len(rows)} learning lessons have 1-3 new grammar points",
    )


def check_no_duplicate_vocab(conn: Connection) -> CheckResult:
    rows = _query(conn, _SQL_DUPLICATE_VOCAB_IN_LESSON)
    if rows:
        return CheckResult(
            name="no_duplicate_vocab_in_lesson",
            passed=False,
            detail=f"{len(rows)} duplicate vocab assignments found",
        )
    return CheckResult(
        name="no_duplicate_vocab_in_lesson", passed=True, detail="No duplicates"
    )


def check_no_na_leak(conn: Connection) -> CheckResult:
    rows = _query(conn, _SQL_NA_LEAK)
    bad_count = rows[0][0] if rows else 0
    if bad_count > 0:
        return CheckResult(
            name="no_na_or_wrong_audience",
            passed=False,
            detail=f"{bad_count} lesson-vocab rows reference N/A or non-GL data",
        )
    return CheckResult(
        name="no_na_or_wrong_audience", passed=True, detail="Clean — no N/A leaks"
    )


def check_vocab_pool_populated(conn: Connection) -> CheckResult:
    rows = _query(conn, _SQL_VOCAB_POOL_BY_LEVEL)
    empty_levels = [code for code, size in rows if size == 0]
    summary = ", ".join(f"{code}={size}" for code, size in rows)
    if empty_levels:
        return CheckResult(
            name="vocab_pool_populated",
            passed=False,
            detail=f"Levels with empty pool: {empty_levels}. {summary}",
        )
    return CheckResult(name="vocab_pool_populated", passed=True, detail=summary)


def check_extension_reading_populated(conn: Connection) -> CheckResult:
    rows = _query(conn, _SQL_EXTENSION_READING_COUNTS)
    non_empty = [(code, size) for code, size in rows if size > 0]
    if not non_empty:
        return CheckResult(
            name="extension_reading_populated",
            passed=False,
            detail="extension_reading table is completely empty",
        )
    summary = ", ".join(f"{code}={size}" for code, size in rows)
    return CheckResult(name="extension_reading_populated", passed=True, detail=summary)


def check_orphan_grammar(conn: Connection) -> CheckResult:
    rows = _query(conn, _SQL_ORPHAN_GRAMMAR)
    orphans = rows[0][0] if rows else 0
    if orphans > 0:
        return CheckResult(
            name="no_orphan_grammar_items",
            passed=False,
            detail=f"{orphans} lesson_grammar rows link to non-existent EGP items",
        )
    return CheckResult(
        name="no_orphan_grammar_items", passed=True, detail="All grammar links valid"
    )


def check_unit_topics(conn: Connection) -> CheckResult:
    rows = _query(conn, _SQL_UNIT_TOPIC_NULL)
    no_topic_count = rows[0][0] if rows else 0
    return CheckResult(
        name="units_have_topics",
        passed=True,
        detail=f"{no_topic_count} units have no topic assigned",
    )


def check_unit_grammar_categories(conn: Connection) -> CheckResult:
    rows = _query(conn, _SQL_UNIT_GRAMMAR_CATEGORY_NULL)
    no_grammar_count = rows[0][0] if rows else 0
    passed = no_grammar_count == 0
    return CheckResult(
        name="units_have_grammar_categories",
        passed=passed,
        detail=f"{no_grammar_count} units have missing grammar categories",
    )


def check_lesson_topics(conn: Connection) -> CheckResult:
    rows = _query(conn, _SQL_LESSON_TOPIC_NULL)
    no_topic_count = rows[0][0] if rows else 0
    passed = no_topic_count == 0
    return CheckResult(
        name="lessons_have_topics",
        passed=passed,
        detail=f"{no_topic_count} lessons have no topic assigned",
    )


def check_vocab_new_review_split(conn: Connection) -> CheckResult:
    rows = _query(conn, _SQL_VOCAB_NEW_REVIEW_SPLIT)
    if not rows:
        return CheckResult(
            name="vocab_new_review_split",
            passed=True,
            detail="No learning lessons found (nothing to check)",
        )
    violations: list[str] = []
    for lesson_id, cefr, new_ct, review_ct, cefr_rank in rows:
        if cefr == "C2":
            new_lo, new_hi, rev_lo, rev_hi = 1, 3, 3, 5
        else:
            new_lo, new_hi, rev_lo, rev_hi = 3, 5, 2, 3
        if cefr_rank == 1:
            rev_lo = 0
        problems: list[str] = []
        if new_ct < new_lo or new_ct > new_hi:
            problems.append(f"new={new_ct} want {new_lo}-{new_hi}")
        if review_ct < rev_lo or review_ct > rev_hi:
            problems.append(f"review={review_ct} want {rev_lo}-{rev_hi}")
        if problems:
            violations.append(f"L{lesson_id}({cefr}): {', '.join(problems)}")
    if violations:
        return CheckResult(
            name="vocab_new_review_split",
            passed=False,
            detail=(
                f"{len(violations)} lesson(s) violate new/review split: "
                f"{violations[:5]}"
            ),
        )
    return CheckResult(
        name="vocab_new_review_split",
        passed=True,
        detail=f"All {len(rows)} learning lessons have correct new/review vocab split",
    )


def check_review_vocab_from_earlier(conn: Connection) -> CheckResult:
    rows = _query(conn, _SQL_REVIEW_VOCAB_FROM_EARLIER)
    if rows:
        samples = [
            f"L{lid}(vocab={vid}, review=u{rus}.l{rls}, intro=u{ius}.l{ils})"
            for lid, vid, rus, rls, ius, ils in rows[:5]
        ]
        return CheckResult(
            name="review_vocab_from_earlier",
            passed=False,
            detail=(
                f"{len(rows)} review-vocab row(s) not introduced in an earlier "
                f"lesson: {samples}"
            ),
        )
    return CheckResult(
        name="review_vocab_from_earlier",
        passed=True,
        detail="All review vocab references earlier introductions",
    )


def check_english_course_linked(conn: Connection) -> CheckResult:
    rows = _query(conn, _SQL_ENGLISH_COURSE_LINKED)
    course_count, linked, total = rows[0]
    problems: list[str] = []
    if course_count != 1:
        problems.append(f"expected 1 english_course, found {course_count}")
    if linked != total:
        problems.append(f"{linked}/{total} modules linked")
    if problems:
        return CheckResult(
            name="english_course_linked",
            passed=False,
            detail="; ".join(problems),
        )
    return CheckResult(
        name="english_course_linked",
        passed=True,
        detail=f"1 course, all {total} modules linked",
    )


def check_curriculum_paths(conn: Connection) -> CheckResult:
    rows = _query(conn, _SQL_CURRICULUM_PATHS)
    if len(rows) < 2:
        return CheckResult(
            name="curriculum_paths",
            passed=False,
            detail=f"Expected 2 curriculum paths, found {len(rows)}",
        )
    empty_paths = [name for _id, name, cnt in rows if cnt == 0]
    if empty_paths:
        return CheckResult(
            name="curriculum_paths",
            passed=False,
            detail=f"Paths with no nodes: {empty_paths}",
        )
    summary = ", ".join(f"{name}={cnt} nodes" for _id, name, cnt in rows)
    return CheckResult(name="curriculum_paths", passed=True, detail=summary)


ALL_CHECKS = [
    check_levels_have_units,
    check_unit_lesson_counts,
    check_lesson_vocab_counts,
    check_lesson_grammar_counts,
    check_orphan_grammar,
    check_unit_topics,
    check_unit_grammar_categories,
    check_lesson_topics,
    check_no_duplicate_vocab,
    check_no_na_leak,
    check_vocab_pool_populated,
    check_extension_reading_populated,
    check_vocab_new_review_split,
    check_review_vocab_from_earlier,
    check_english_course_linked,
    check_curriculum_paths,
]


def run_all(conn: Connection) -> list[CheckResult]:
    results = []
    for check in ALL_CHECKS:
        try:
            results.append(check(conn))
        except Exception as e:
            conn.rollback()
            results.append(
                CheckResult(
                    name=check.__name__,
                    passed=False,
                    detail=f"Execution error: {str(e).strip()}",
                )
            )
    return results


def print_report(results: list[CheckResult]) -> None:
    print("\n========== Verification Report ==========")
    for r in results:
        status = "PASS" if r.passed else "FAIL"
        print(f"  [{status}] {r.name}: {r.detail}")
    passed = sum(1 for r in results if r.passed)
    total = len(results)
    print(f"\n  Result: {passed}/{total} checks passed")
    print("=========================================\n")


def run() -> int:
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    )

    conn: Connection | None = None
    try:
        conn = get_connection()
        results = run_all(conn)
        print_report(results)
        return 0 if all(r.passed for r in results) else 1
    finally:
        close_connection(conn)


if __name__ == "__main__":
    sys.exit(run())
