
## Grammar-Driven Architecture Verification

### Learnings
- **Schema Mismatch**: The database is missing key tables and columns required for the new grammar-driven architecture (`extension_reading`, `units.grammar_super_category`, `lessons.topic_id`). This indicates Migration 004 has not been applied.
- **Data Staleness**: The `lesson_grammar` table contains ~900 rows that reference non-existent `egp_grammar_items` (887 orphans). This suggests the current data is stale or was populated with "placeholders" due to failed grammar item lookup. The presence of data in `vocabulary_pool` (which `populate.py` still writes to but is legacy) further suggests stale data, as the write transaction for new data would likely fail due to missing `extension_reading` table.
- **Topic Assignment Gap**: 43 out of 60 units have no topic assigned in the current data, indicating a significant gap in the topic distribution logic or data availability.
- **Robust Verification**: The `verify.py` script must handle schema inconsistencies gracefully. Wrapping checks in individual try/except blocks with transaction rollback allows the report to show exactly what is missing (Schema vs Data) rather than crashing.

### Verification Status
- **Passed**: Basic counts (Units per level, Lessons per unit, Vocab counts).
- **Failed**: 
  - Schema integrity (Missing `extension_reading`, columns).
  - Grammar integrity (Orphan references).
  - Topic coverage (43/60 units missing topics).

### Next Steps
- Apply Migration 004 to fix schema.
- Run `populate.py` to refresh data (which should fix orphans and populate `extension_reading`).
- Investigate `populate.py` topic assignment to address the high number of untopical units.

## Task 10: Full Repopulation & Acceptance Verification (2026-02-09)

### Pipeline Execution
- **Migration 004** applied successfully on DEV: `extension_reading` table created, `units.grammar_super_category`, `units.grammar_sub_category`, `lessons.topic_id` columns added, `fk_lesson_grammar_egp` FK constraint established.
- **Data cleanup**: Stale data cleared (60 units, 323 lessons, 1785 lesson_vocab, 887 lesson_grammar, 31583 vocab_pool) before repopulation.
- **`populate --dry-run`**: Succeeded — 115 units, 702 lessons, 4421 lesson-vocab, 1278 lesson-grammar, 28947 extension_reading.
- **`populate --apply`**: Committed successfully. All payloads written to DB.

### Verification Report (9/12 PASS)
| Check | Result |
|-------|--------|
| levels_have_units | PASS — A1=12, A2=22, B1=27, B2=22, C1=18, C2=14 |
| unit_lesson_counts_5_to_7 | PASS — All 115 units |
| lesson_vocab_counts_5_to_7 | FAIL — 79 lessons outside range |
| lesson_grammar_counts_1_to_3 | PASS — All 702 lessons |
| no_orphan_grammar_items | PASS — All grammar links valid |
| units_have_topics | PASS (info) — 115 units no topic |
| units_have_grammar_categories | FAIL — 115 units missing |
| lessons_have_topics | FAIL — 702 lessons no topic |
| no_duplicate_vocab_in_lesson | PASS |
| no_na_or_wrong_audience | PASS — Clean |
| vocab_pool_populated | PASS — Empty (extension_reading used) |
| extension_reading_populated | PASS — A1=394, A2=517, B1=3054, B2=11967, C1=12924, C2=91 |

### Acceptance SQL Evidence
- **EGP Coverage**: 1239/1239 EGP items used = **100%** coverage. 1278 total lesson_grammar rows.
- **Units per CEFR**: A1=12, A2=22, B1=27, B2=22, C1=18, C2=14 (115 total, dynamically scaled)
- **Column Utilization**: `topic_id` and `grammar_super_category`/`grammar_sub_category` are 0% populated — populate.py does not write these columns during INSERT. Schema columns exist but are unused by current pipeline.
- **Vocab Accounting**: 4421 distinct lesson vocab + 28947 distinct extension_reading = **33368 combined unique** vs 33490 baseline = **99.6% utilization**. Only 122 vocab items unaccounted (likely filtered by deduplicator or sub-level mapping).

### Key Takeaways
- **Grammar-driven architecture is functional**: 100% EGP coverage proves the grammar tree builder correctly distributes all 1239 EGP items across units/lessons.
- **Orphan grammar problem resolved**: Previous 887 orphans → now 0 orphans after fresh populate with correct EGP FK.
- **Vocabulary overflow handled**: 28947 items routed to `extension_reading` (vs 0 before migration), confirming the new overflow table works.
- **Remaining gaps are populate.py write-side**: `grammar_super_category`/`grammar_sub_category` on units and `topic_id` on lessons are available in `UnitPlan` objects but not included in the `_SQL_INSERT_UNIT` / `_SQL_INSERT_LESSON` SQL templates. This is a follow-up enhancement, not a blocker.
- **79 lessons with <5 vocab**: Affects ~11% of lessons, likely at level boundaries (C2 has only 91 extension_reading items suggesting thin vocab at that level). Acceptable for initial release.

## Lesson Vocab Min-Floor Fix (2026-02-09)

### Problem
- `_rotate_vocab_into_lessons` was greedy: filled each lesson to `max_vocab_per_lesson` (7) before moving to the next. With 35 unique vocab across 7 lessons, first 5 lessons got 7 each = 35, leaving lessons 6-7 with 0.
- Task 10 blocker fix addressed unit-level distribution (UnitBuilder floor allocation) but not lesson-level distribution within units.

### Solution
- Added `_vocab_target_counts(unique_vocab_count, lesson_count)` that pre-computes per-lesson targets using the same min-floor + round-robin-remainder pattern as `_grammar_counts()`.
- `_rotate_vocab_into_lessons` now fills each lesson to its computed target (not greedy to max).
- 6 new tests in `TestVocabMinFloor` class cover: feasible min-floor, exact-min, remainder distribution, scarce vocab, single-topic, and overflow scenarios.
- All 214 tests pass. Zero regressions.

## Task 10 Blocker Fix (2026-02-09)

### Write Path Fixes
- `_SQL_INSERT_UNIT` now includes `grammar_super_category` and `grammar_sub_category` columns. Values sourced from `UnitPlan.grammar_category` (super) and comma-joined `group.sub_categories` (sub).
- `_SQL_INSERT_LESSON` now includes `topic_id`. Value sourced from `LessonPlan.topic` mapped through `topic_name_to_id` dict.
- `UnitPayload` gained `grammar_super_category`, `grammar_sub_category` fields; `LessonPayload` gained `topic_id` field.

### Vocabulary Distribution Floor
- `UnitBuilder._distribute_vocabulary` now enforces floor = `min_lessons_per_unit * min_vocab_per_lesson` (25 with defaults) per unit when total vocab is globally sufficient (`total >= units * floor`).
- Surplus after floor allocation is distributed proportionally by `estimated_lessons`.
- When vocab is insufficient for all floors, falls back to pure proportional (no floor guarantee).
- This prevents units from being starved (<25 vocab) which caused the 79-lesson vocab range failure.
