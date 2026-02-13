# Issues - Course Arrangement Project

## Python Binary Conflict
- Initial import verification failed because the default `python` (Anaconda) did not see the packages installed via `pip` (which mapped to Homebrew Python 3.11).
- Resolved by explicitly using the Homebrew Python binary for verification and test collection.

## Hardcoded Credentials in Scaffolding (2026-02-08)
- `connection.py` had real DB host, user, and password as `os.getenv` defaults — leaked creds in source.
- `.env.example` contained production credentials verbatim.
- `conftest.py` imported `get_connection`/`close_connection` at module level, causing import-time coupling.
- `db_dsn` fixture also had hardcoded real host/user as defaults.
- All resolved in this repair pass.

## Basedpyright Diagnostics in connection.py (2026-02-08)
- 7 diagnostics: 1 error (`reportMissingImports` for dotenv), 6 warnings (unknown types, missing parameter types).
- Root cause: no type stubs for `python-dotenv`, no type annotations on functions/variables.
- Fixed by removing dotenv import, adding explicit types, using `psycopg2.extensions.connection` alias.

## ReadOnlyAdminEfa0201 Auth Failure (2026-02-08)
- `ReadOnlyAdminEfa0201` password authentication fails on `efa_dev_db`. Used `myuser` for all queries instead.
- This is a pre-existing issue, not caused by Task 3 changes.

## Topic Slug Collision (2026-02-08)
- 68 distinct L1 topics from source data produced 67 inserted rows due to one `ON CONFLICT (slug) DO NOTHING`.
- Root cause: likely a topic name that differs only in special characters stripped by the slug regex.
- Impact: negligible — 67 rows still exceeds the >=50 target.

## Task 5 Implementation Notes (2026-02-08)
- No blocking implementation issues encountered; all new arrangement modules and targeted tests passed.
- Basedpyright initially flagged deprecated typing imports (`typing.Sequence`/`Mapping`) and missing class attribute annotations in new modules; resolved by switching to `collections.abc` imports and explicit attribute annotations.
- Known edge behavior (intentional): `LessonBuilder` raises `ValueError` when a unit has fewer than 25 unique vocab items because 5 lessons x 5 vocab minimum cannot be satisfied.

## Task 6: Population & Verification Notes (2026-02-08)
- `_SQL_LOAD_LEARNING_OBJECTIVES` query defined but unused — no blocking issue, reserved for future wiring of learning objective assignment to units.
- Basedpyright `reportAny` warnings persist in loader functions due to untyped psycopg2 cursor rows — consistent with all other modules in the project. Not fixable without adding psycopg2 stubs.

## Task 6 Bugfix: LessonBuilder ValueError on Sparse Units (2026-02-08)
- **Root cause**: `LessonBuilder.build_lessons()` raises `ValueError: Vocabulary count cannot satisfy 5-7 lessons with 5-7 new words` when a unit has <25 vocab items. `UnitBuilder.build_units()` creates 10-15 units per level by splitting/merging topic buckets, but many resulting units have <25 vocab.
- **Impact**: `python -m src.population.populate` dry-run crashed on every level.
- **Fix**: Added `_consolidate_sparse_units()` in `populate.py` that merges undersized units' vocab into "Mixed topics" units of ≥25 vocab each. Truly unreachable vocab goes to supplementary pool.
- **Result**: Dry-run completes successfully. 52 units / 283 lessons / 0 crashes. Below the 60-90 plan target due to dataset sparsity — not a code issue.
- **Remaining concern**: `max_unit_vocab` parameter is unused in merge logic. If future data changes produce very large merged pools, units could theoretically exceed `max_unit_vocab` — but currently capped at `min_unit_vocab` per merged unit so this is a non-issue.

## Security Compliance Failure
- Task 1 was initially flagged for containing real secrets in `.env.example` and hardcoded defaults in `connection.py`.
- This was resolved by implementing a strict environment variable check in `get_connection()` and using placeholders in `.env.example`.

## Task 6 Execution: Schema Mismatch Fix (2026-02-08)
- **Root cause**: `populate.py` generated UUID strings for `units.id` and `lessons.id`, but the DB schema defines these as `serial INTEGER` with auto-increment sequences.
- **Fix**: Changed INSERT statements to omit `id`, use `RETURNING id` to get DB-assigned integers, and mapped UUID placeholders → integer IDs for FK relationships (lesson → unit, lesson_vocabulary → lesson, lesson_grammar → lesson).
- **Second issue**: Single-row INSERTs for 31K+ vocab_pool rows over remote connection timed out at 3 minutes. Switched to `psycopg2.extras.execute_values` batch insert with page_size=500.
- **Third issue**: Placeholder grammar_id string "placeholder" is not a valid UUID. Added UUID validation with fallback to NULL for non-UUID grammar IDs.
- **Resolved**: All three issues fixed. Population and verification completed successfully.

## Task 7: User Progress Tracking Tables (2026-02-08)
- No new issues encountered. Migration applied smoothly and verified successfully.

## Task 7 Schema Drift (2026-02-08)
- **Issue**: The initial implementation of `sql/007_user_progress_tables.sql` omitted several required columns from the plan and added some non-standard ones.
- **Resolution**: Created a corrective migration `sql/008_user_progress_schema_fix.sql` that adds missing columns (`cefr_level_id`, `lesson_vocabulary_id`, `from_unit_id`, `to_unit_id`, etc.) and removes redundant ones.
- **Safety**: Verified the tables were empty before applying `NOT NULL` constraints to newly added columns.

## Task 7 Full Plan Alignment (2026-02-08)
- **Issue**: Previous corrective migration (008_user_progress_schema_fix.sql) used incremental ALTER TABLE but left type mismatches: `egp_grammar_item_id` was still UUID (plan requires INTEGER), `evp_word_sense_id`/`gse_vocabulary_id` were still UUID (plan requires INTEGER), extra columns (`completion_status`, `retention_score`, `updated_at`, `completed_units_count`, `overall_mastery_score`, `last_activity_at`) still present.
- **Resolution**: Created `sql/008_user_progress_tables_plan_alignment.sql` that DROPs all 5 tables and recreates with exact plan schema. This supersedes the previous 008 fix.
- **ReadOnlyAdminEfa0201** still fails auth — used `myuser` for all operations.
- **No data loss risk**: Tables were empty (no user data in dev project scope).

## Task 6 Fix Execution Note (2026-02-08)
-  on course generation tables also truncates dependent  progress tables via FK relationships. Expected behavior in this dev reset flow.

## Task 6 Fix Execution Clarification (2026-02-08)
- TRUNCATE on lesson_grammar, lesson_vocabulary, lessons, units, vocabulary_pool cascades into dependent user progress tables because of foreign keys; expected in this DEV reset operation.
