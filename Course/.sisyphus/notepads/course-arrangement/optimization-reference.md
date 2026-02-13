# Course Arrangement Optimization Reference

Generated: 2026-02-08
Project: `/Users/zwdm1/EfaEngDir/Course`

## 1) What Has Been Completed

- End-to-end course arrangement pipeline is implemented and executed using EVP/EGP/GSE data in `efa_dev_db`.
- Tasks 1-7 from `.sisyphus/plans/course-arrangement.md` are completed and plan checkboxes are fully marked.
- Python project scaffold, CEFR/topic/audience utilities, arrangement algorithm, population scripts, and verification scripts are all in place.
- Course data has been written to DB successfully (`populate --apply`) and verified.
- User progress tracking schema has been created and aligned to plan via corrective migration.

## 2) Final Verified Runtime State (DB)

- Course structure populated and verified:
  - CEFR levels: A1/A2/B1/B2/C1/C2 all present.
  - Units per level: 10 each (within required 10-15).
  - Lesson constraints: each unit has 5-7 lessons.
  - Vocabulary constraints: each lesson has 5-7 new vocab items.
  - Grammar constraints: each lesson has 1-3 grammar items.
  - Data hygiene: no N/A leakage into course content.
  - Vocabulary pool populated for all levels.
- User progress tables present and verified:
  - `user_course_progress`
  - `user_lesson_completions`
  - `user_vocabulary_mastery`
  - `user_grammar_mastery`
  - `user_adaptive_events`

## 3) Key Files and Their Roles

- Pipeline and algorithm
  - `src/population/populate.py`: main load/plan/build/write pipeline.
  - `src/population/verify.py`: 6 read-only verification checks.
  - `src/arrangement/deduplicator.py`: sense-level dedup and stable sorting.
  - `src/arrangement/level_planner.py`: level capacity and unit target planning.
  - `src/arrangement/unit_builder.py`: topic bucketing and unit construction.
  - `src/arrangement/lesson_builder.py`: lesson packing (vocab/grammar bounds).

- Mapping utilities
  - `src/models/cefr.py`: CEFR normalization and sort mapping.
  - `src/models/topic.py`: GSE topics JSON parsing and primary topic selection.
  - `src/models/audience.py`: audience filters (GL/adult_general/academic).

- SQL schema/migrations
  - `sql/003_course_structure_tables.sql`: course structure tables + seeds.
  - `sql/007_user_progress_tables.sql`: initial user-progress schema (later corrected).
  - `sql/008_user_progress_tables_plan_alignment.sql`: corrective alignment to plan.

- Evidence and notes
  - `.sisyphus/evidence/task-6-apply.txt`
  - `.sisyphus/evidence/task-6-level-stats.txt`
  - `.sisyphus/evidence/task-6-constraints.txt`
  - `.sisyphus/evidence/task-6-verify.txt`
  - `.sisyphus/evidence/task-7-tables.txt`
  - `.sisyphus/evidence/task-7-fk-constraints.txt`
  - `.sisyphus/evidence/task-7-columns.txt`
  - `.sisyphus/notepads/course-arrangement/learnings.md`
  - `.sisyphus/notepads/course-arrangement/issues.md`
  - `.sisyphus/notepads/course-arrangement/decisions.md`

## 4) Critical Design Decisions Already Made

- Source data remains immutable; cleaning is done via views, not destructive edits.
- DB writes are opt-in (`--apply`), dry-run is default safety mode.
- All inserts use idempotent pattern (`ON CONFLICT DO NOTHING`) where applicable.
- Population write path uses DB-assigned integer IDs for `units` and `lessons` (`RETURNING id` mapping).
- Batch insert strategy (`execute_values`) is used for large volume tables (notably `vocabulary_pool`).
- Sparse unit handling was enhanced to guarantee minimum unit count per CEFR level.
- User progress schema was corrected to match plan-required columns and FK relationships.

## 5) Known Constraints and Caveats

- DB account note: `myuser` is operational; `ReadOnlyAdminEfa0201` authentication fails in current env.
- Basedpyright warnings exist in `src/population/populate.py` mainly around untyped psycopg2 rows (`Any`), but tests and runtime verification pass.
- `populate.py` has reserved/unwired pieces for future learning-objective mapping expansion.

## 6) Verified Commands (Reference)

```bash
python -m pytest tests/ -q
python -m compileall src tests

DB_HOST='111.229.142.51' DB_PORT='5432' DB_NAME='efa_dev_db' DB_USER='myuser' DB_PASSWORD='12345678zWD..' \
python -m src.population.populate --apply

DB_HOST='111.229.142.51' DB_PORT='5432' DB_NAME='efa_dev_db' DB_USER='myuser' DB_PASSWORD='12345678zWD..' \
python -m src.population.verify
```

## 7) Optimization Opportunities (Next Iteration)

- Type-safety hardening in `populate.py` loader layer (reduce pyright `Any` warnings with typed row adapters/dataclasses).
- Improve adaptive-path readiness:
  - add query helpers/views for next-review queues (`next_review_at`, `mastery_level`),
  - benchmark indexes for high-frequency recommendation queries.
- Add regression tests around sparse-unit backfill behavior to protect 10-15 unit guarantee.
- Add migration metadata/version tracking if future schema iterations increase.
- Evaluate level distribution quality metrics (topic diversity, progression smoothness) beyond hard constraints.

## 8) Handoff Guidance for Future AI

- Start from this file + evidence folder before changing logic.
- Treat `sql/008_user_progress_tables_plan_alignment.sql` as canonical for Task 7 schema.
- For repopulation, clear generated course tables first when you need deterministic recounts.
- After any algorithm/data changes, always re-run:
  1) `pytest`,
  2) `populate --apply`,
  3) `verify`,
  4) CEFR level/unit/lesson SQL spot checks.
