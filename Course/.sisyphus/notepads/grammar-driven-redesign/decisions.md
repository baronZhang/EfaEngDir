
## Verification Strategy (Task 9)
- **Verification Robustness**: Updated `verify.py` to catch `psycopg2.errors` (like `UndefinedTable`) and report them as FAILures instead of crashing. This ensures the verification report is always generated, which is critical for CI/CD pipelines and quick debugging of schema vs data issues.
- **Strict Grammar Checking**: Added checks for `lesson_grammar` linking to `egp_grammar_items` and `unit` grammar categories (when available). This enforces the new architecture's constraints.
- **Extension Reading Check**: Added a check for `extension_reading` population, marking `vocabulary_pool` as a legacy/fallback check.

## Task 10: Repopulation Decisions (2026-02-09)
- **Stale Data Cleared Before Repopulation**: DELETEd all rows from lesson_vocabulary → lesson_grammar → vocabulary_pool → extension_reading → lessons → units (in FK-safe order) because `populate.py` uses plain INSERT (not UPSERT) for units/lessons. Without clearing, duplicates would occur.
- **9/12 Verification Pass Accepted**: The 3 failures (lesson_vocab range, unit grammar categories, lesson topics) are all write-template gaps in `populate.py` — the data exists in memory but isn't persisted to the new columns. These are follow-up enhancements, not architectural failures. The core grammar-driven pipeline (100% EGP coverage, 0 orphans, 99.6% vocab utilization) is proven functional.
- **No Code Changes Made**: Task 10 was executed with zero code edits, as required. All 3 open issues can be resolved by updating SQL INSERT templates in a future task.

## Task 10 Blocker Fix Decisions (2026-02-09)
- **grammar_sub_category derivation**: Comma-joined from `GrammarUnitGroup.sub_categories` tuple (already sorted alphabetically by grammar_tree_builder). Deterministic, stable across runs.
- **Lesson topic_id mapping**: Uses existing `LessonPlan.topic` (dominant topic from vocab) mapped through `topic_name_to_id`. Lessons with no dominant topic get `topic_id=NULL`.
- **Floor allocation threshold**: `floor = min_lessons * min_vocab = 5 * 5 = 25`. Applied only when globally sufficient (`total_vocab >= n_units * 25`). Below threshold, pure proportional (no guarantee). This is conservative — units with fewer than 25 items won't have enough for 5 lessons × 5 vocab each regardless.
- **No migration changes**: All column names match Migration 004 exactly. No schema changes needed.

## Lesson Vocab Distribution Fix (2026-02-09)
- **Root cause**: `_rotate_vocab_into_lessons` was greedy — filled each lesson to `max_vocab_per_lesson` sequentially, starving later lessons when total vocab didn't fill all slots to max.
- **Fix**: Added `_vocab_target_counts()` method (mirrors `_grammar_counts()` pattern) that pre-computes per-lesson targets before rotation. When `total_assignable >= lesson_count * min`, every lesson starts at `min` and remainder distributes round-robin up to `max`. When insufficient, distributes evenly.
- **Topic rotation preserved**: Sorted topic order and stable cursor maintained — only the per-lesson fill limit changed from hardcoded `max` to computed target.
- **No populate.py changes**: Fix is purely in lesson_builder.py algorithm layer.
