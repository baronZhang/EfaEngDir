# Learnings - Course Arrangement Project

## Python Environment
- Multiple Python installations (Homebrew vs Anaconda) can cause import issues.
- Always verify the binary being used: `/opt/homebrew/opt/python@3.11/bin/python3.11` worked for the installed dependencies.

## psycopg2-binary
- Installing `psycopg2-binary` is the most reliable way to get PostgreSQL connectivity without installing system-level `libpq`.

## Project Initialization
- Ensuring `__init__.py` files are present in all subdirectories is crucial for package discovery in Python.

## Task 1 Scaffolding Repair (2026-02-08)
- `os.getenv("KEY", "default")` with real credentials as defaults is a security anti-pattern; use `os.getenv("KEY")` with explicit `ValueError` for missing vars.
- Lazy imports inside pytest fixtures prevent import-time side effects (e.g., DB connection attempts during `--collect-only`).
- `.env.example` must never contain real credentials — only placeholder strings.

## Basedpyright Diagnostics Fix (2026-02-08)
- `from dotenv import load_dotenv` triggers `reportMissingImports` when `python-dotenv` stubs aren't available to pyright — removed since `.env` loading is handled externally.
- `from __future__ import annotations` enables PEP 604 `X | None` syntax on Python 3.9+, avoiding deprecated `typing.Optional`.
- `psycopg2.extensions.connection` provides a concrete type alias for connection objects, satisfying pyright's type checker.
- Verified `dotenv` import is removed from `src/db/connection.py`.
- Confirmed `| None` typing style is preferred over `Optional` in `src/db/connection.py`.

## Task 3 Schema Design (2026-02-08)
- Source table PKs (`gse_vocabulary`, `evp_word_senses`, `egp_grammar_items`) are all UUID type — FK refs in new tables must use UUID, not INTEGER.
- `ReadOnlyAdminEfa0201` user auth fails; `myuser` works for both read and write. Issue pre-existing, not introduced by this task.
- GSE vocabulary topics JSONB is doubly-nested: `[[{id, level, description}, ...]]` — need `jsonb_array_elements()` twice to unwrap.
- Clean view `v_clean_gse_vocabulary` has 33,490 rows (audience=GL, no N/A); full `gse_vocabulary` has 41,402.
- L1 topics from clean view (GL only): 37 unique. From full dataset (all audiences): 68 unique. Topics are taxonomy, not audience-specific.
- `CREATE TABLE IF NOT EXISTS` + `ON CONFLICT DO NOTHING` pattern works well for idempotent DB migrations.
- `gse_learning_objective_id` in `units` typed as UUID to match `gse_learning_objectives.id`.

## Task 4: CEFR/Topic/Audience Utilities (2026-02-08)
- `dict[str, Any]` is preferred over `dict[str, Union[str, int]]` for heterogeneous value dicts — avoids pyright type narrowing issues when accessing specific keys that are known to be `str` or `int`.
- `_PAREN_RE` regex pattern `\s*\([\d\s\-–]+\)\s*$` handles both ASCII hyphen and en-dash in GSE range annotations.
- GSE topics JSONB can arrive as either a Python list (already parsed by psycopg2) or a JSON string — `parse_topics_payload` handles both.
- `frozenset` for audience constants prevents accidental mutation and signals immutability to readers.
- 120 synthetic tests cover all 10 CEFR sub-levels, boundary GSE scores, malformed topic inputs, and audience predicate edge cases.

## Task 5: Arrangement Algorithm Modules (2026-02-08)
- A shared deterministic sort key for vocabulary (`gse`, then `word`, then `sense_id`) keeps level/unit/lesson outputs stable across shuffled inputs.
- Using `collections.abc` typing imports plus explicit class attribute annotations avoids basedpyright deprecation and unannotated-attribute warnings.
- A "fill from minimum" count splitter (`minimum * buckets`, then distribute remainder up to `maximum`) is a simple way to guarantee 5-7 vocab and 1-3 grammar bounds when totals are feasible.
- Treating duplicate sense IDs as supplementary at lesson-build time preserves hard uniqueness in lesson assignments without discarding data.

## Task 6: Population & Verification Modules (2026-02-08)
- `build_payloads()` is a pure function (no DB, no side effects) — takes pre-loaded dicts, returns `PopulationResult` with all insertable payloads. This enables dry-run testing without any DB connection.
- Round-robin grammar distribution (`_distribute_grammar`) sorted by GSE before distributing ensures even spread across units while maintaining difficulty ordering.
- `verify.py` uses only SELECT queries and returns exit code 0/1 — safe to run repeatedly in CI without DB mutation risk.
- `_SQL_LOAD_LEARNING_OBJECTIVES` query is defined but not yet consumed by `build_payloads()` — reserved for future use when learning objective assignment is wired up.

## Task 6 Bugfix: Sparse Unit Consolidation (2026-02-08)
- Skip-only approach (routing undersized units to supplementary pool) loses too much vocab — 67 of 90 units skipped, only 23 viable.
- Greedy merge of undersized units' deduplicated vocab into 25-item batches recovers 29 additional "Mixed topics" units → 52 total.
- `_consolidate_sparse_units` must deduplicate merged vocab by `sense_id` because items from different topic-units may share senses.
- The `max_unit_vocab` parameter is accepted by the function signature but not used in the current greedy fill — each merged unit gets exactly `min_unit_vocab` items to maximize unit count.
- Per-level breakdown: A1=8u, A2=9u, B1=9u, B2=8u, C1=9u, C2=9u — evenly distributed.

## Security and Configuration Compliance
- Hardcoding credentials in source code or including them in `.env.example` is a significant security risk.
- Using `python-dotenv` for local development and relying on environment variables for configuration ensures portability and security.
- Validating presence of required environment variables early (e.g., in the connection factory) prevents cryptic errors later in the execution flow.

## Task 6 Execution: Data Population & Verification (2026-02-08)
- DB schema uses serial INTEGER PKs for `units` and `lessons` — populate.py originally generated UUID strings for these, causing `InvalidTextRepresentation` errors. Fixed by omitting `id` from INSERT, using `RETURNING id` to get auto-generated integers, and mapping them for FK references.
- `psycopg2.extras.execute_values` with `page_size=500` is essential for bulk inserts over remote connections — 31,783 vocab_pool rows via single-row inserts timed out (>3 min), batched inserts completed in ~16 seconds.
- Placeholder grammar IDs ("placeholder" string) are invalid UUIDs — must be coerced to NULL before inserting into `egp_grammar_item_id` UUID column.
- Final population: 52 units, 283 lessons, 1585 lesson-vocab, 782 lesson-grammar, 31783 vocab pool entries.
- All 6 verification checks passed: level coverage, unit lesson counts (5-7), lesson vocab counts (5-7), no duplicates, no N/A leaks, vocab pool populated.
- `ReadOnlyAdminEfa0201` still fails auth — all DB operations used `myuser` account.

## Task 7: User Progress Tracking Tables (2026-02-08)
- Created 5 new tables for tracking user progress: `user_course_progress`, `user_lesson_completions`, `user_vocabulary_mastery`, `user_grammar_mastery`, and `user_adaptive_events`.
- FK alignment: `user_id` columns typed as `BIGINT` to match `users.id`; course-related FKs (`unit_id`, `lesson_id`) typed as `INTEGER` to match serial IDs.
- SRS readiness: `user_vocabulary_mastery` and `user_grammar_mastery` include `next_review_at` and `mastery_level` fields, indexed for efficient scheduling queries.
- SQL comments: Added `COMMENT ON TABLE` for all 5 tables to provide in-DB documentation.

## Task 7 Schema Correction (2026-02-08)
- Reconciled proactive schema additions with the plan's strict SQL contract.
- Using `ALTER TABLE` with `ADD COLUMN IF NOT EXISTS` and `DROP COLUMN IF EXISTS` is an effective way to fix schema drift without rewriting migration history.
- Verified that `BIGINT` is the actual type for `users.id`, which supersedes the `INTEGER` recommendation in the plan for proper FK alignment.
- Added `lesson_vocabulary_id` to `user_vocabulary_mastery` to link SRS progress directly to lesson assignments.

## Task 7 Full Plan Alignment Migration (2026-02-08)
- DROP+CREATE is cleaner than incremental ALTER TABLE when correcting multiple column type mismatches (UUID→INTEGER) and removing/adding several columns simultaneously.
- Migration 008 strategy: DROP CASCADE all 5 user_* tables, then CREATE fresh with exact plan columns. Safe because no production user data.
- FK types confirmed: `users.id` = BIGINT, `cefr_levels/units/lessons/lesson_vocabulary.id` = INTEGER. Plan says `user_id INTEGER REFERENCES users(id)` but actual `users.id` is BIGINT — used BIGINT for `user_id` columns.
- `egp_grammar_item_id`, `gse_vocabulary_id`, `evp_word_sense_id` typed as INTEGER per plan (not UUID), since plan doesn't add FK constraints to source tables for these columns.
- 16 indexes created covering user_id, next_review_at, FK columns, and event_type.
- COMMENT ON TABLE applied to all 5 tables for in-DB documentation.
- Total: 12 FK constraints, 39 columns, 2 UNIQUE constraints across 5 tables.

## Task 6 Fix: CEFR Unit Minimum Backfill (2026-02-08)
- Added a donor-rebalance step in  after sparse-unit consolidation: reclaim surplus vocab from large units while keeping each donor at >=25 vocab, then build mixed-topic backfill units of 25 vocab each.
- This preserves hard constraints (5-7 lessons/unit, 5-7 new vocab/lesson, 1-3 grammar/lesson) while guaranteeing the per-level minimum of 10 units when enough level vocab exists.
- Post-fix apply result: 60 units total with A1-C2 all at 10 units; verify.py remains 6/6 PASS.

## Task 6 Fix Note Clarification (2026-02-08)
- Donor rebalance was implemented in src/population/populate.py after sparse-unit consolidation to create backfill units while preserving at least 25 vocabulary items per donor unit.
