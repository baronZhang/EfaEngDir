
- `argparse` mutually exclusive groups are effective for enforcing --apply/--dry-run separation while maintaining a default safety state.
- Defining explicit type aliases (like `PoolPayload`) for complex tuples significantly improves code readability and satisfies strict type checkers complaining about missing generic arguments.

## Task 7: lesson_vocabulary complete rebuild (2026-02-11)

- Rebuild execution order used safely: backup count verification (5017) -> dry-run -> apply -> SQL integrity validation set.
- Rebuild is deterministic across repeated runs: dry-run/apply produced stable totals (`new=3004`, `review=2030`, `total=5034`).
- Review-introduction ordering validation passes when ordered by `(unit.sort_order, lesson.sort_order, lesson.id)` within CEFR, not by lesson sort_order alone.
## Task 4 fix: first-lesson review exception (2026-02-11)

- First learning lesson per CEFR level has no prior lessons to draw review vocab from — review_ct=0 is correct, not a violation.
- `ROW_NUMBER() OVER (PARTITION BY cl.id ORDER BY u.sort_order, l.sort_order)` reliably identifies the first lesson per CEFR level.
- Window functions can be combined with aggregate functions by wrapping the aggregate in a subquery.
## Task 4 fix: review-from-earlier cross-unit ordering (2026-02-11)

- `lessons.sort_order` is per-unit (resets each unit), so comparing it across units is invalid. Must use `(u.sort_order, l.sort_order, l.id)` tuple for curriculum ordering.
- PostgreSQL row-value comparison `(a, b, c) >= (x, y, z)` does lexicographic ordering natively — no need for complex CASE expressions.
- The LATERAL subquery ORDER BY must also use the full tuple to find the true earliest introduction.

## Task 8: lesson_summaries.key_vocabulary update (2026-02-11)

- Updated `key_vocabulary` for 632 learning lessons based on `is_new=true` assignments in `lesson_vocabulary`.
- `is_new=true` filter ensures `key_vocabulary` reflects the target words of each learning lesson, excluding review items.
- Verified that review lessons have 0 entries in `lesson_vocabulary` after Task 7 redistribution, so their summaries were left untouched per instructions.
- Used transaction-safe `psql` update and provided a Python script `src/population/update_key_vocabulary.py` for reproducibility.
## Task 9: Generate enhanced lesson rows (2026-02-11)

- Review lesson `sort_order` is safely updatable (no unique constraint on `(unit_id, sort_order)` — only a btree index).
- Review lessons have 0 `lesson_vocabulary` rows but 115 `lesson_summaries` rows; sort_order shift doesn't affect FK integrity since FKs reference `lesson.id`, not `sort_order`.
- Idempotency via `existing_types` set check per unit: if practice+task already exist, skip; if assessment+project already exist at module boundary, skip.
- Module boundary detection via `DISTINCT ON (m.id) ... ORDER BY m.id, u.sort_order DESC` reliably finds the last unit per module.
- New lesson counts after Task 9: learning=632, practice=115, task=115, review=115, assessment=48, project=48 (total=1073, was 747).
## Task 9 fix: topic_id backfill (2026-02-11)

- `units.topic_id` is NULL for all 115 units — cannot use as topic source for new lessons.
- Learning lessons within a unit have varying `topic_id` values (multiple distinct topics per unit), so the first learning lesson's topic_id was chosen as a deterministic, consistent representative.
- Backfill SQL with `WHERE topic_id IS NULL AND lesson_type IN (...)` makes the operation idempotent — re-runs update 0 rows.

## Task 11: reading_content schema validation (2026-02-11)

- Verified that `reading_content` schema is correctly initialized with essential indexes (`lesson_id`, `unit_id`, `cefr_level_id`) and table comments.
- Confirmed the table remains schema-only (0 rows) to prevent premature data population during optimization phases.
- Idempotent SQL migrations (`CREATE INDEX IF NOT EXISTS`) are used to ensure schema consistency without disrupting existing objects.
## Task 10: Generate lesson_summaries for new lessons (2026-02-11)

- SQL `INSERT...SELECT...LEFT JOIN...WHERE ls.id IS NULL` pattern provides natural idempotency — re-runs insert 0 rows without needing explicit deduplication logic.
- Grammar focus for practice/task summaries aggregated from unit's learning lesson summaries via `STRING_AGG(DISTINCT ...)`, producing comprehensive sub-category lists.
- Assessment/project summaries aggregate grammar across entire module (all units) by joining through `units.module_id`.
- `key_vocabulary` for new lesson types derived from `UNNEST(STRING_TO_ARRAY(...))` + `STRING_AGG(DISTINCT word, ...)` to union all learning-lesson vocab within scope (unit or module).
- Total summaries post-insert: 1073 (1:1 with lessons). Breakdown: learning=632, review=115, practice=115, task=115, assessment=48, project=48.

## Task 12: Define and Populate 2 Learner Paths (2026-02-11)

- `execute_values` with `page_size=500` efficiently bulk-inserts 2472 path_nodes and 460 lesson_variants in a single transaction (~0.6s total write time).
- Idempotency via DELETE+re-INSERT is simpler and more robust than complex UPSERT logic for path_nodes (no natural unique constraint on node rows). The delete-before-insert pattern within a single transaction is atomic.
- Placeholder path IDs (`__placeholder__{slug}`) during planning phase allow building the complete node/variant list before DB-assigned UUIDs are available, then resolving during apply.
- Module ordering within CEFR levels is the core differentiator between paths — unit and lesson ordering within modules remains unchanged.
- `ON CONFLICT (lesson_id, path_id)` on lesson_variants provides safe upsert for the unique constraint defined in Task 1 migration.
