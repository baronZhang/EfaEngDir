"""Populate vocabulary_pool table with unused GSE vocabulary.

Identifies vocabulary not currently assigned to any lesson and populates
the vocabulary_pool table for use in spaced repetition and supplementary exercises.
Includes special handling for C2 level to address vocabulary starvation.
"""

from __future__ import annotations

import argparse
import logging
from dataclasses import dataclass

from psycopg2.extensions import connection as Connection
from psycopg2.extras import execute_values

from src.db.connection import close_connection, get_connection
from src.models.cefr import CEFR_LEVELS, gse_to_cefr
from src.models.topic import primary_topic

logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Type Aliases
# ---------------------------------------------------------------------------

# cefr_level_id, topic_id, gse_vocabulary_id, pool_type, gse_score
PoolPayload = tuple[int, int | None, str, str, int]

# ---------------------------------------------------------------------------
# SQL Queries
# ---------------------------------------------------------------------------

_SQL_LOAD_CEFR_LEVELS = """
SELECT id, code FROM cefr_levels;
"""

_SQL_LOAD_TOPICS = """
SELECT id, name FROM topics;
"""

_SQL_LOAD_USED_VOCAB = """
SELECT DISTINCT gse_vocabulary_id
FROM lesson_vocabulary
WHERE gse_vocabulary_id IS NOT NULL;
"""

_SQL_LOAD_ALL_GL_VOCAB = """
SELECT id, gse, topics, audience_type
FROM gse_vocabulary
WHERE audience_type = 'GL'
  AND gse IS NOT NULL;
"""

_SQL_TRUNCATE_POOL = """
TRUNCATE TABLE vocabulary_pool RESTART IDENTITY;
"""

_SQL_INSERT_POOL = """
INSERT INTO vocabulary_pool
    (cefr_level_id, topic_id, gse_vocabulary_id, pool_type, gse_score)
VALUES %s;
"""

# ---------------------------------------------------------------------------
# Dataclasses
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class VocabCandidate:
    id: str
    gse: int
    topic_name: str | None


# ---------------------------------------------------------------------------
# Logic
# ---------------------------------------------------------------------------


def load_mappings(conn: Connection) -> tuple[dict[str, int], dict[str, int]]:
    """Load CEFR level and Topic mappings."""
    cur = conn.cursor()

    # CEFR Levels
    cur.execute(_SQL_LOAD_CEFR_LEVELS)
    cefr_map = {row[1]: row[0] for row in cur.fetchall()}

    # Topics
    cur.execute(_SQL_LOAD_TOPICS)
    topic_map = {row[1]: row[0] for row in cur.fetchall()}

    cur.close()
    return cefr_map, topic_map


def get_unused_candidates(conn: Connection) -> list[VocabCandidate]:
    """Get all GL vocabulary items that are not currently used in lessons."""
    cur = conn.cursor()

    # Get used IDs
    cur.execute(_SQL_LOAD_USED_VOCAB)
    used_ids = {str(row[0]) for row in cur.fetchall()}
    logger.info("Found %d currently used vocabulary items.", len(used_ids))

    # Get all GL vocab
    cur.execute(_SQL_LOAD_ALL_GL_VOCAB)
    rows = cur.fetchall()
    logger.info("Found %d total GL vocabulary items.", len(rows))

    candidates = []
    for row in rows:
        vocab_id = str(row[0])
        if vocab_id in used_ids:
            continue

        raw_gse = row[1]
        try:
            gse_val = int(raw_gse)
        except (ValueError, TypeError):
            continue

        candidates.append(
            VocabCandidate(id=vocab_id, gse=gse_val, topic_name=primary_topic(row[2]))
        )

    logger.info(" Identified %d unused candidates.", len(candidates))
    cur.close()
    return candidates


def generate_payloads(
    candidates: list[VocabCandidate],
    cefr_map: dict[str, int],
    topic_map: dict[str, int],
) -> list[PoolPayload]:
    """Generate insert payloads for vocabulary_pool."""
    payloads: list[PoolPayload] = []

    c2_id = cefr_map.get("C2")

    for cand in candidates:
        # Determine CEFR level from GSE score
        level_code = gse_to_cefr(cand.gse)
        if not level_code:
            continue

        level_id = cefr_map.get(level_code)
        if not level_id:
            continue

        # Map topic
        topic_id = topic_map.get(cand.topic_name) if cand.topic_name else None

        # 1. Add to General Pool (pool_type='supplementary')
        payloads.append((level_id, topic_id, cand.id, "supplementary", cand.gse))

        # 2. C2 Special Case: Cross-level supplement
        # Include C1-high words (76-84) in C2 pool
        if c2_id and 76 <= cand.gse <= 84:
            payloads.append((c2_id, topic_id, cand.id, "cross_level_supp", cand.gse))

    return payloads


def print_summary(payloads: list[PoolPayload], cefr_map: dict[str, int]) -> None:
    """Print summary of proposed changes."""
    # Reverse map for display
    id_to_cefr = {v: k for k, v in cefr_map.items()}

    counts = {}
    type_counts = {}

    for p in payloads:
        lvl_id = p[0]
        p_type = p[3]
        lvl_code = id_to_cefr.get(lvl_id, "Unknown")

        counts[lvl_code] = counts.get(lvl_code, 0) + 1

        key = (lvl_code, p_type)
        type_counts[key] = type_counts.get(key, 0) + 1

    print("\n" + "=" * 60)
    print("  VOCABULARY POOL POPULATION — SUMMARY")
    print("=" * 60)

    for code in CEFR_LEVELS:
        total = counts.get(code, 0)
        print(f"\n  Level {code}: {total} items")

        # Breakdown by type
        supp = type_counts.get((code, "supplementary"), 0)
        if supp > 0:
            print(f"    - supplementary:        {supp}")

        cross = type_counts.get((code, "cross_level_supp"), 0)
        if cross > 0:
            print(f"    - cross_level_supp:     {cross}")

    print("\n  TOTAL ROWS TO INSERT:", len(payloads))
    print("=" * 60 + "\n")


def write_to_db(conn: Connection, payloads: list[PoolPayload]) -> None:
    """Execute DB writes."""
    cur = conn.cursor()
    try:
        logger.info("Truncating vocabulary_pool table...")
        cur.execute(_SQL_TRUNCATE_POOL)

        logger.info("Inserting %d rows...", len(payloads))
        execute_values(cur, _SQL_INSERT_POOL, payloads, page_size=1000)

        conn.commit()
        logger.info("Successfully populated vocabulary_pool.")

    except Exception:
        conn.rollback()
        logger.exception("Database write failed. Rolled back.")
        raise
    finally:
        cur.close()


def run(apply: bool = False) -> None:
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    )

    conn = get_connection()
    try:
        cefr_map, topic_map = load_mappings(conn)
        candidates = get_unused_candidates(conn)
        payloads = generate_payloads(candidates, cefr_map, topic_map)

        print_summary(payloads, cefr_map)

        if apply:
            write_to_db(conn, payloads)
        else:
            logger.info("Dry-run complete. Use --apply to write to database.")

    finally:
        close_connection(conn)


def main() -> None:
    parser = argparse.ArgumentParser(description="Populate vocabulary_pool table.")
    group = parser.add_mutually_exclusive_group()
    group.add_argument(
        "--apply",
        action="store_true",
        help="Execute database writes (TRUNCATE + INSERT).",
    )
    group.add_argument(
        "--dry-run",
        action="store_true",
        help="Run without writing to database (default).",
    )
    args = parser.parse_args()
    run(apply=args.apply)


if __name__ == "__main__":
    main()
