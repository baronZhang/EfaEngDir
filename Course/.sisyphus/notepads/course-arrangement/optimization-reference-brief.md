# Course Arrangement - AI Brief Context (1-Page)

## Project Goal
Use EVP + EGP + GSE data in `efa_dev_db` to build structured courses (CEFR -> Unit -> Lesson), plus user progress tracking schema for adaptive learning.

## Final Status (Verified)
- Plan tasks completed: 1-7 (all checkboxes done in `.sisyphus/plans/course-arrangement.md`).
- Tests: `152 passed`.
- Population + verification passed with DB writes applied.
- CEFR unit counts now satisfy requirement: A1/A2/B1/B2/C1/C2 = 10 units each (within 10-15 target).
- Lesson constraints satisfied:
  - 5-7 lessons per unit
  - 5-7 new vocab per lesson
  - 1-3 grammar per lesson
- No N/A/wrong-audience leakage.

## Canonical Schema/Migration Files
- Course structure: `sql/003_course_structure_tables.sql`
- User progress (initial): `sql/007_user_progress_tables.sql`
- User progress (corrected to plan): `sql/008_user_progress_tables_plan_alignment.sql`  <- use this as source of truth

## Core Runtime Files
- `src/population/populate.py` - load/plan/build/write pipeline
- `src/population/verify.py` - read-only validation (6 checks)
- `src/arrangement/*.py` - dedup, level planning, unit building, lesson building
- `src/models/{cefr,topic,audience}.py` - normalization and mapping utilities

## Key Implementation Notes
- DB safety: dry-run default; writes only with `--apply`.
- Insert strategy: idempotent patterns + batched inserts (`execute_values`) for large payloads.
- ID mapping: units/lessons use DB integer IDs via `RETURNING id`.
- Sparse-unit fix implemented: backfill/rebalance ensures min 10 units per CEFR level.

## Evidence Files
- Task 6:
  - `.sisyphus/evidence/task-6-apply.txt`
  - `.sisyphus/evidence/task-6-level-stats.txt`
  - `.sisyphus/evidence/task-6-constraints.txt`
  - `.sisyphus/evidence/task-6-verify.txt`
- Task 7:
  - `.sisyphus/evidence/task-7-tables.txt`
  - `.sisyphus/evidence/task-7-fk-constraints.txt`
  - `.sisyphus/evidence/task-7-columns.txt`

## Known Caveats
- `ReadOnlyAdminEfa0201` auth fails in this env; `myuser` works.
- Basedpyright warnings remain around untyped psycopg2 row handling (`Any`) in `populate.py`; runtime/test gates still pass.

## Re-Run Checklist (for future optimization)
1. `python -m pytest tests/ -q`
2. `python -m src.population.populate --apply` (with DB env vars)
3. `python -m src.population.verify` (with DB env vars)
4. SQL spot checks: CEFR unit/lesson distribution + constraints
