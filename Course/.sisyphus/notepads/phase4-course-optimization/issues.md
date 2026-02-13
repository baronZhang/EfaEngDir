# Issues


- Static analysis flagged `Any` usage from `GSE_CEFR_MAPPING`; resolved by runtime type narrowing before float conversion.
- Static analysis flagged ignored return values from `setdefault`; resolved by explicit conditional assignments for deterministic clarity.
- Local LSP environment cannot resolve `pytest` import typing stubs; tests still execute and pass in runtime.
## Task 1: Schema Migration (2026-02-11)

- `ReadOnlyAdminEfa0201` password authentication failed on efa_dev_db — all DB access done via `myuser` instead. May need credential update or the read-only user may not exist on this DB.
- Plan spec had `reading_content.topic_id uuid REFERENCES topics(id)` but `topics.id` is `integer` — corrected to `INTEGER` in migration. Other downstream tasks referencing this table should use `INTEGER` for topic FK.
## Task 3: Populate English Course Entity (2026-02-11)

- Docker `psql -f - <<EOF` execution was unreliable in this environment, returning successfully but not applying changes. Switched to `psql -c "SQL"` for immediate application.
## Task 4: Update verify.py (2026-02-11)

- No `.env` file exists in the repo — verify.py requires DB_HOST/DB_PORT/DB_NAME/DB_USER/DB_PASSWORD env vars. Must be set inline or via `.env` file for runtime execution.
- Check name changed from `lesson_vocab_counts_5_to_7` → `lesson_new_vocab_counts`. Any downstream parsing of verify output by name will break.
- `check_vocab_pool_populated` behavior change: was always-pass when empty, now fails when empty. This means verify.py exit code will be 1 until Task 6 populates the pool.
## Task 5: Integrate Vocabulary Algorithm with DB Data Loading (2026-02-11)

- File was corrupted by incremental edits in prior session: duplicate `def run()` declarations, orphaned `write_assignments` body merged into first `run()`, undefined `conn`/`result` references. Required full-file replacement via edit tool.
- No `.env` file in repo — `vocab_rebuild.py` (like all DB scripts) requires `DB_HOST/DB_PORT/DB_NAME/DB_USER/DB_PASSWORD` env vars set inline or via `.env` file.
- Vocabulary loading takes ~22 seconds for 33K items due to JSONB topic parsing — may want to optimize for Task 7 if full pipeline is slow.
- `load_cefr_level_ids` is loaded but only used in `write_assignments` path (not dry-run). Could be lazy-loaded to save a query in dry-run mode.

## Task 7: lesson_vocabulary complete rebuild (2026-02-11)

- Post-write review-count bound checks surfaced 6 violations where the first learning lesson in each CEFR has `review_ct=0`:
  - non-C2: `(lesson_id, cefr) = (2520,A1), (2600,A2), (2742,B1), (2917,B2), (3061,C1)`
  - C2: `(lesson_id, cefr) = (3175,C2)`
- All other required integrity checks passed (is_new split present, new-count bounds, duplicates, review ordering, total row range).

## Task 8: lesson_summaries.key_vocabulary update (2026-02-11)

- `ReadOnlyAdminEfa0201` authentication continues to fail; all operations performed with `myuser`.
- Found that old `key_vocabulary` entries in `lesson_summaries` were completely stale (different counts and words) following the Task 7 redistribution.
## Task 9 fix: topicless lessons (2026-02-11)

- `verify.py` check `lessons_have_topics` failed because 326 new practice/task/assessment/project lessons were inserted without `topic_id`.
- Root cause: `units.topic_id` is NULL for all 115 units, so inheriting from unit was impossible.
- Fix: inherit `topic_id` from the first learning lesson (by `sort_order`) within the same unit via a correlated subquery in `_SQL_LOAD_UNITS`.
- Backfill SQL targets only `lesson_type IN ('practice','task','assessment','project') AND topic_id IS NULL` — safe for existing learning/review rows.

## Task 12: Define and Populate 2 Learner Paths (2026-02-11)

- No issues encountered. Dry-run, apply, validation, and idempotency all passed on first attempt.
