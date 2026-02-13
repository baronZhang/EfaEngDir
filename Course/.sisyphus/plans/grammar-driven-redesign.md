# Grammar-Driven Course Redesign

## TL;DR

> **Quick Summary**: Complete redesign of the course arrangement system from vocabulary-driven to grammar-driven. EGP Grammar (1,239 items) becomes the 100%-covered backbone; vocabulary is maximized via topic-rotation scenarios per grammar lesson; remaining vocabulary goes to a new `extension_reading` table.
> 
> **Deliverables**:
> - Enriched `GrammarItem` model with EGP fields (super_category, sub_category, can_do_statement)
> - New `GrammarTreeBuilder` — groups EGP items by super_category into Units
> - Rewritten `LevelPlanner` — dynamic unit count based on grammar quantity
> - Rewritten `UnitBuilder` — grammar-category-based unit organization
> - Rewritten `LessonBuilder` — grammar-first + topic-rotating vocab selection
> - New DB migration: `extension_reading` table, fix `lesson_grammar` FK, update `units` table
> - Rewritten `populate.py` orchestrator loading EGP grammar as primary source
> - Updated `verify.py` with grammar-driven validation checks
> - Full TDD test suite for all rewritten modules
> - Repopulated database with 100% EGP grammar coverage
> 
> **Estimated Effort**: Large
> **Parallel Execution**: YES - 3 waves
> **Critical Path**: Task 1 → Task 2 → Task 3 → Task 4/5 → Task 6/7 → Task 8 → Task 9 → Task 10

---

## Context

### Original Request
User discovered that the current course arrangement (60 units, 283 lessons) covers only ~4.7% of vocabulary and ~16-35% of GSE grammar. The core issue: the system is vocabulary-driven with grammar as a passive passenger. User wants to flip the model so grammar (EGP) is the 100%-covered backbone and vocabulary coverage is maximized through practice scenarios.

### Interview Summary
**Key Discussions**:
- Grammar must be 100% covered — EGP grammar tree as the learning roadmap
- Vocabulary coverage maximized by using different topic scenarios when practicing each grammar point
- Remaining vocabulary → new `extension_reading` table
- Unit count per level is dynamic (not fixed 10-15), determined by grammar quantity
- Topics demoted from Unit-level to Lesson-level (each lesson selects a topic scenario)
- Lesson constraints preserved: 5-7 vocab, 1-3 grammar per lesson
- Vocab selection: Level-matched + topic-rotation (no semantic matching needed)
- Test strategy: TDD with existing pytest infrastructure

**Research Findings**:
- `lesson_grammar.egp_grammar_item_id` actually references `gse_grammar.id` (misnamed FK!) — 887 unique GSE grammar IDs, 0 EGP matches
- EGP Grammar: 1,239 items with hierarchical structure (20+ super_categories, 90 sub_categories)
- EGP per level: A1≈109-112, A2≈288-297, B1≈334-342, B2≈214-248, C1≈130-136, C2≈112-113
- GSE Vocabulary per level: A1=1442, A2=1639, B1=1507, B2=5100, C1=14129, C2=644
- Current `GrammarItem` model is minimal (only grammar_id + gse) — needs enrichment
- Current algorithm: round-robin distribution, no grouping, `grammar_topic` field loaded but ignored
- `v_clean_gse_grammar` view filters audience_type IN ('adult_general', 'academic')

### Metis Review
**Identified Gaps** (addressed):
- EGP table schema confirmation → Auto-resolved: confirmed via DB query (UUID PK, super_category, sub_category, cefr_level, guideword, can_do_statement, example, lexical_range)
- Count discrepancy (1,196 vs 1,239) → Deferred to Phase 0 data validation task
- `units.topic_id` handling → User chose: drop topic_id, topic demoted to Lesson level
- Vocab selection strategy → User chose: Level-matched + topic rotation
- Lesson constraints → User chose: keep existing (5-7 vocab, 1-3 grammar)
- GSE Grammar role → Excluded from core; available as reference data in DB
- Super_category imbalance risk → Handled via consolidation logic for small categories

---

## Work Objectives

### Core Objective
Replace the vocabulary-driven course arrangement engine with a grammar-driven engine where EGP Grammar items are the organizing backbone, achieving 100% EGP coverage with maximized vocabulary coverage through topic-rotating practice scenarios.

### Concrete Deliverables
- New SQL migration file: `sql/004_grammar_driven_redesign.sql`
- New module: `src/arrangement/grammar_tree_builder.py`
- Rewritten: `src/arrangement/level_planner.py`
- Rewritten: `src/arrangement/unit_builder.py`
- Rewritten: `src/arrangement/lesson_builder.py`
- Rewritten: `src/population/populate.py`
- Updated: `src/population/verify.py`
- Updated: `src/models/domain.py` (or wherever GrammarItem lives)
- New/rewritten tests: `tests/test_grammar_tree_builder.py`, `tests/test_level_planner.py`, `tests/test_unit_builder.py`, `tests/test_lesson_builder.py`
- Repopulated database with grammar-driven course structure

### Definition of Done
- [x] `python -m pytest tests/ -v` → 0 failures
- [x] 100% EGP grammar items assigned to lessons (SQL verification)
- [x] Every CEFR level has dynamically-sized units based on its grammar count
- [x] Every vocabulary item is either in a lesson OR in extension_reading (zero orphans)
- [x] `python -m src.population.populate --dry-run` succeeds
- [x] `python -m src.population.populate --apply` populates DB
- [x] `python -m src.population.verify` passes all checks

### Must Have
- 100% EGP Grammar coverage across all CEFR levels
- Dynamic unit count per level (not hardcoded 10-15)
- Grammar-category-based unit organization (super_category grouping)
- Topic-rotating vocabulary selection per lesson
- `extension_reading` table for overflow vocabulary
- TDD test coverage for all arrangement modules
- `--apply` / dry-run safety preserved
- Deterministic output (same input → same arrangement)
- Idempotent DB migration

### Must NOT Have (Guardrails)
- No NLP/ML for grammar-vocabulary semantic matching
- No learning path optimization beyond EGP's own ordering
- No multi-level grammar recycling (no A1 grammar revisited at B2)
- No config file extraction (keep `__init__` defaults)
- No new Python dependencies (keep psycopg2-binary + python-dotenv + pytest)
- No touching `src/models/cefr.py`, `src/models/topic.py`, `src/models/audience.py`
- No touching `src/db/connection.py`
- No frontend/UI work
- No AI Activity generation logic
- No YL or SSGL audience content
- No modifications to source data tables (GSE, EGP, EVP)

---

## Verification Strategy (MANDATORY)

> **UNIVERSAL RULE: ZERO HUMAN INTERVENTION**
>
> ALL tasks in this plan MUST be verifiable WITHOUT any human action.
> This is NOT conditional — it applies to EVERY task, regardless of test strategy.

### Test Decision
- **Infrastructure exists**: YES (pytest, 8 test files)
- **Automated tests**: TDD (tests first, then implementation)
- **Framework**: pytest (`python -m pytest tests/ -v`)

### TDD Structure per Task

Each implementation TODO follows RED-GREEN-REFACTOR:
1. **RED**: Write failing test first — test file created, test command fails
2. **GREEN**: Implement minimum code to pass
3. **REFACTOR**: Clean up while keeping green

### Agent-Executed QA Scenarios (MANDATORY — ALL tasks)

Every task includes specific verification scenarios executed via Bash (pytest, SQL queries, dry-run commands). No human testing required.

**Evidence Requirements:**
- Test output captured for all pytest runs
- SQL query results captured for coverage verification
- Dry-run output captured for populate verification
- All evidence referenced by specific command in acceptance criteria

---

## Execution Strategy

### Parallel Execution Waves

```
Wave 1 (Start Immediately — Data & Schema):
├── Task 1: Phase 0 — EGP Data Validation & Discovery
└── Task 2: Schema Migration (004_grammar_driven_redesign.sql)

Wave 2 (After Wave 1 — Model & Algorithm, parallelizable):
├── Task 3: GrammarItem Model Enrichment + EGP Loader
├── Task 4: GrammarTreeBuilder (new module)
├── Task 5: LevelPlanner Rewrite
└── (Task 4, 5 can start after Task 3 completes)

Wave 3 (After Wave 2 — Assembly & Verification):
├── Task 6: UnitBuilder Rewrite
├── Task 7: LessonBuilder Rewrite
├── Task 8: Populate.py Orchestrator Rewrite
├── Task 9: Verify.py Update
└── Task 10: Full Repopulation & Acceptance

Critical Path: 1 → 2 → 3 → 4 → 6 → 8 → 10
Parallel Speedup: ~30% faster than pure sequential
```

### Dependency Matrix

| Task | Depends On | Blocks | Can Parallelize With |
|------|------------|--------|---------------------|
| 1 | None | 2, 3 | — |
| 2 | 1 | 8, 10 | — |
| 3 | 1 | 4, 5, 6, 7 | 2 |
| 4 | 3 | 6 | 5 |
| 5 | 3 | 6, 8 | 4 |
| 6 | 4, 5 | 8 | 7 |
| 7 | 3 | 8 | 6 |
| 8 | 2, 5, 6, 7 | 9, 10 | — |
| 9 | 8 | 10 | — |
| 10 | All (8, 9) | None | — |

### Agent Dispatch Summary

| Wave | Tasks | Recommended Dispatch |
|------|-------|---------------------|
| 1 | 1, 2 | Sequential (2 depends on 1's data findings) |
| 2 | 3 → then 4+5 parallel | 3 first, then dispatch 4 and 5 in parallel |
| 3 | 6+7 parallel → 8 → 9 → 10 | 6 and 7 parallel, then sequential chain |

---

## TODOs

---

- [x] 1. Phase 0: EGP Data Validation & Discovery

  **What to do**:
  - Connect to DEV DB and validate EGP grammar source data
  - Run queries to confirm exact EGP item counts per CEFR level
  - Resolve count discrepancy (some agents reported 1,196 total, others 1,239)
  - Query EGP super_category × cefr_level distribution matrix
  - Identify any NULL super_category, NULL cefr_level, or other anomalies
  - Check for duplicate EGP items (same can_do_statement at same level)
  - Determine how many units each level needs based on grammar grouping
  - Check if `v_clean_gse_vocabulary` (the vocab view) has a `primary_topic` field for topic-rotation
  - Document findings in a concise summary for downstream tasks

  **Must NOT do**:
  - Modify any database tables
  - Create any files outside of stdout/test output
  - Make assumptions about counts — query everything

  **Recommended Agent Profile**:
  - **Category**: `quick`
  - **Skills**: [`efa-db`]
    - `efa-db`: Direct DB access required for all validation queries

  **Parallelization**:
  - **Can Run In Parallel**: NO (foundation for everything)
  - **Parallel Group**: Wave 1 - Sequential first
  - **Blocks**: Tasks 2, 3, 4, 5, 6, 7, 8, 9, 10
  - **Blocked By**: None

  **References**:

  **Pattern References**:
  - `src/population/populate.py:28-52` — Existing `_SQL_LOAD_*` constants show how grammar is currently queried (uses `v_clean_gse_grammar`)
  - `src/population/populate.py:140-160` — `load_grammar()` function shows current CEFR bucketing logic

  **API/Type References**:
  - `egp_grammar_items` table — columns: id (UUID), super_category, sub_category, cefr_level, guideword, can_do_statement, example, lexical_range
  - `v_clean_gse_vocabulary` view — need to confirm column list (especially `primary_topic`)
  - `gse_vocabulary` table — source for vocabulary with `audience`, `cefr_level`, `gse`, `primary_topic`

  **Documentation References**:
  - `.sisyphus/drafts/coverage-optimization.md` — Current draft with all research findings and DB data
  - `.sisyphus/notepads/course-arrangement/decisions.md` — Previous design decisions
  - `.sisyphus/notepads/course-arrangement/learnings.md` — Technical learnings from Phase 1

  **Queries to Run**:
  ```sql
  -- 1. Exact EGP counts per CEFR level
  SELECT cefr_level, COUNT(*) FROM egp_grammar_items GROUP BY cefr_level ORDER BY cefr_level;
  
  -- 2. Super_category × CEFR level matrix
  SELECT cefr_level, super_category, COUNT(*) as cnt 
  FROM egp_grammar_items GROUP BY cefr_level, super_category 
  ORDER BY cefr_level, cnt DESC;
  
  -- 3. Anomaly detection
  SELECT COUNT(*) as total,
         COUNT(*) FILTER (WHERE super_category IS NULL) as null_super,
         COUNT(*) FILTER (WHERE sub_category IS NULL) as null_sub,
         COUNT(*) FILTER (WHERE cefr_level IS NULL) as null_cefr
  FROM egp_grammar_items;
  
  -- 4. Duplicate detection
  SELECT cefr_level, can_do_statement, COUNT(*) 
  FROM egp_grammar_items GROUP BY cefr_level, can_do_statement 
  HAVING COUNT(*) > 1;
  
  -- 5. Vocabulary view columns
  SELECT column_name FROM information_schema.columns 
  WHERE table_name = 'v_clean_gse_vocabulary' ORDER BY ordinal_position;
  
  -- 6. Unit sizing estimate (items per super_category per level)
  SELECT cefr_level, super_category, COUNT(*) as items,
         CEIL(COUNT(*)::numeric / 3) as est_lessons_needed
  FROM egp_grammar_items GROUP BY cefr_level, super_category
  ORDER BY cefr_level, items DESC;
  ```

  **Acceptance Criteria**:

  **Agent-Executed QA Scenarios:**

  ```
  Scenario: Validate EGP data completeness
    Tool: Bash (DB query via efa-db skill)
    Preconditions: DEV DB accessible
    Steps:
      1. Run all 6 queries above
      2. Assert: Total EGP count matches expected ~1,239
      3. Assert: null_super = 0 (or document exceptions)
      4. Assert: null_cefr = 0 (or document exceptions)
      5. Assert: All 6 CEFR levels (A1-C2) have items
      6. Capture super_category × level matrix for downstream use
    Expected Result: Complete data profile with zero surprises
    Evidence: Query results captured in stdout

  Scenario: Validate vocabulary view has topic field
    Tool: Bash (DB query)
    Steps:
      1. Query v_clean_gse_vocabulary columns
      2. Assert: 'primary_topic' or 'topic' column exists
    Expected Result: Topic field confirmed for rotation algorithm
    Evidence: Column list in stdout
  ```

  **Commit**: YES
  - Message: `docs(phase0): document EGP data validation findings`
  - Files: Update to `.sisyphus/notepads/course-arrangement/learnings.md` with findings
  - Pre-commit: N/A (read-only task)

---

- [x] 2. Schema Migration: Grammar-Driven Tables

  **What to do**:
  - Create `sql/004_grammar_driven_redesign.sql` with ALL schema changes needed:
    1. Create `extension_reading` table (level_id FK, vocabulary references, topic, metadata)
    2. Alter `units` table: drop `topic_id` FK (or make nullable), add `grammar_super_category VARCHAR` and `grammar_sub_category VARCHAR` columns
    3. Alter `lesson_grammar` table: ensure `egp_grammar_item_id` correctly references `egp_grammar_items(id)` — may need to drop existing FK if it points to wrong table, recreate
    4. Add `topic_id` or `topic` column to `lessons` table (topic demoted from Unit to Lesson)
    5. Create indexes for new columns
  - Migration must be IDEMPOTENT (safe to run multiple times)
  - Follow pattern from existing `sql/003_course_structure_tables.sql`
  - Write test to verify migration runs cleanly

  **Must NOT do**:
  - Drop any source data tables (gse_vocabulary, egp_grammar_items, evp_words, gse_grammar)
  - Delete existing data (migration adds/alters structure only)
  - Add columns that don't have a clear consumer in the plan

  **Recommended Agent Profile**:
  - **Category**: `unspecified-low`
  - **Skills**: [`efa-db`]
    - `efa-db`: Need DB access to verify current schema before writing migration

  **Parallelization**:
  - **Can Run In Parallel**: NO (needs Task 1 findings)
  - **Parallel Group**: Wave 1 - after Task 1
  - **Blocks**: Tasks 8, 10
  - **Blocked By**: Task 1

  **References**:

  **Pattern References**:
  - `sql/003_course_structure_tables.sql` — Existing schema pattern to follow (CREATE TABLE IF NOT EXISTS, indexes, FKs)
  - `sql/003_course_structure_tables.sql` — `vocabulary_pool` table structure (reference for extension_reading design)

  **API/Type References**:
  - `units` table — current columns include: id, level_id, unit_code, title, topic_id, sort_order, learning_objective_id
  - `lessons` table — current columns include: id, unit_id, lesson_code, sort_order, lesson_type
  - `lesson_grammar` table — current columns: id, lesson_id, egp_grammar_item_id, sort_order
  - `egp_grammar_items` table — PK is UUID type

  **Documentation References**:
  - `.sisyphus/drafts/coverage-optimization.md` — Design decisions table (extension_reading = new table, topic demoted to Lesson)
  - Task 1 output — actual schema verification results

  **Acceptance Criteria**:

  **TDD:**
- [x] Write test that runs migration SQL on a test schema and verifies: extension_reading table exists, units has grammar columns, lessons has topic reference, lesson_grammar FK points to egp_grammar_items

  **Agent-Executed QA Scenarios:**

  ```
  Scenario: Migration runs idempotently
    Tool: Bash (psql via efa-db)
    Preconditions: DEV DB accessible
    Steps:
      1. Run: psql -f sql/004_grammar_driven_redesign.sql (first run)
      2. Assert: No errors
      3. Run: psql -f sql/004_grammar_driven_redesign.sql (second run)
      4. Assert: No errors (idempotent)
    Expected Result: Migration succeeds on both runs
    Evidence: psql output captured

  Scenario: New tables and columns exist
    Tool: Bash (SQL query)
    Steps:
      1. Query: SELECT COUNT(*) FROM information_schema.tables WHERE table_name = 'extension_reading'
      2. Assert: count = 1
      3. Query: SELECT column_name FROM information_schema.columns WHERE table_name = 'units' AND column_name IN ('grammar_super_category', 'grammar_sub_category')
      4. Assert: both columns exist
      5. Query: SELECT column_name FROM information_schema.columns WHERE table_name = 'lessons' AND column_name = 'topic_id'
      6. Assert: topic_id exists on lessons table
    Expected Result: All schema changes present
    Evidence: Query results captured

  Scenario: FK constraint on lesson_grammar points to egp_grammar_items
    Tool: Bash (SQL query)
    Steps:
      1. Query constraint info for lesson_grammar.egp_grammar_item_id
      2. Assert: FK references egp_grammar_items(id)
    Expected Result: Correct FK relationship
    Evidence: Constraint definition captured
  ```

  **Commit**: YES
  - Message: `feat(schema): add grammar-driven redesign migration (004)`
  - Files: `sql/004_grammar_driven_redesign.sql`
  - Pre-commit: `python -m pytest tests/ -v`

---

- [x] 3. GrammarItem Model Enrichment & EGP Loader

  **What to do**:
  - Enrich `GrammarItem` dataclass to include EGP fields:
    ```python
    @dataclass(frozen=True, slots=True)
    class GrammarItem:
        grammar_id: str          # egp_grammar_items.id (UUID)
        super_category: str      # e.g. "MODALITY", "CLAUSES"
        sub_category: str        # e.g. "ability", "permission"
        cefr_level: str          # e.g. "A1", "B2"
        can_do_statement: str    # pedagogical descriptor
        guideword: str | None = None
        example: str | None = None
        gse: int | None = None   # optional GSE score if available
    ```
  - Update all existing references to GrammarItem (use `lsp_find_references`)
  - Create new SQL query constant `_SQL_LOAD_EGP_GRAMMAR` to load from `egp_grammar_items` (not `v_clean_gse_grammar`)
  - Create `load_egp_grammar()` function in populate.py (or a new loader module)
  - Ensure backward compatibility: old `load_grammar()` can still load GSE grammar if needed for reference

  **Must NOT do**:
  - Break existing tests before rewriting them
  - Remove GSE grammar loading entirely (demoted, not deleted)
  - Add new dependencies

  **Recommended Agent Profile**:
  - **Category**: `unspecified-low`
  - **Skills**: []

  **Parallelization**:
  - **Can Run In Parallel**: YES (with Task 2)
  - **Parallel Group**: Wave 2 - start after Task 1
  - **Blocks**: Tasks 4, 5, 6, 7
  - **Blocked By**: Task 1

  **References**:

  **Pattern References**:
  - `src/arrangement/lesson_builder.py:12-14` — Current `GrammarItem` dataclass (minimal: grammar_id + gse)
  - `src/arrangement/deduplicator.py:11-24` — `@dataclass(frozen=True, slots=True)` pattern to follow for model design
  - `src/population/populate.py:28-52` — `_SQL_LOAD_*` constant pattern for new EGP query
  - `src/population/populate.py:140-160` — Current `load_grammar()` function to use as reference for `load_egp_grammar()`

  **API/Type References**:
  - `egp_grammar_items` table — id (UUID), super_category, sub_category, cefr_level, guideword, can_do_statement, example, lexical_range
  - `src/models/domain.py` — Check if GrammarItem is also defined here (may be imported from lesson_builder)

  **Test References**:
  - `tests/test_lesson_builder.py:5-29` — Test factory function pattern for creating test GrammarItems
  - `tests/conftest.py` — Shared fixtures

  **Tool Guidance**:
  - Use `lsp_find_references` on `GrammarItem` (lesson_builder.py:12) to find all usage sites
  - Use `ast_grep_search` for `grammar_items: Sequence[GrammarItem]` to find function signatures needing update

  **Acceptance Criteria**:

  **TDD:**
- [x] RED: Write test for enriched GrammarItem creation with all EGP fields
- [x] RED: Write test for `load_egp_grammar()` returning GrammarItems grouped by CEFR level
- [x] GREEN: Implement enriched model + loader
- [x] `python -m pytest tests/test_lesson_builder.py -v` → PASS

  **Agent-Executed QA Scenarios:**

  ```
  Scenario: GrammarItem model has all EGP fields
    Tool: Bash (python)
    Steps:
      1. python -c "from src.arrangement.lesson_builder import GrammarItem; g = GrammarItem(grammar_id='test', super_category='MODALITY', sub_category='ability', cefr_level='A1', can_do_statement='Can express ability'); print(g.super_category, g.sub_category)"
      2. Assert: stdout contains "MODALITY ability"
    Expected Result: Model accepts all EGP fields
    Evidence: stdout captured

  Scenario: EGP loader returns items grouped by level
    Tool: Bash (python with DB)
    Steps:
      1. python -c "from src.population.populate import load_egp_grammar; from src.db.connection import get_connection; conn = get_connection(); result = load_egp_grammar(conn); print({k: len(v) for k, v in result.items()})"
      2. Assert: Keys include 'A1', 'A2', 'B1', 'B2', 'C1', 'C2'
      3. Assert: Total items across all levels ≈ 1,239
    Expected Result: All EGP items loaded and bucketed
    Evidence: Dict with level counts in stdout
  ```

  **Commit**: YES
  - Message: `feat(models): enrich GrammarItem with EGP fields and add EGP loader`
  - Files: `src/arrangement/lesson_builder.py`, `src/population/populate.py`, `tests/test_lesson_builder.py`
  - Pre-commit: `python -m pytest tests/ -v`

---

- [x] 4. GrammarTreeBuilder — New Module

  **What to do**:
  - Create `src/arrangement/grammar_tree_builder.py` — new module that groups EGP grammar items into a tree structure for unit organization
  - Core logic:
    1. Receive list of `GrammarItem` for a CEFR level
    2. Group by `super_category` → these become unit "themes"
    3. Within each group, sub-group by `sub_category` → these become lesson focuses
    4. Handle edge cases: super_categories with very few items (< 3) → consolidate into adjacent/related categories
    5. Handle edge cases: super_categories with many items → split into multiple units
  - Output: `List[GrammarUnitGroup]` where each group defines a unit's grammar content
  - Design new dataclass `GrammarUnitGroup`:
    ```python
    @dataclass(frozen=True, slots=True)
    class GrammarUnitGroup:
        super_category: str          # primary grammar theme
        sub_categories: list[str]    # sub_categories covered
        grammar_items: list[GrammarItem]  # all items in this unit
        estimated_lessons: int       # ceil(len(items) / max_grammar_per_lesson)
    ```

  **Must NOT do**:
  - Add NLP/ML for category similarity
  - Introduce external config files
  - Handle cross-level grammar

  **Recommended Agent Profile**:
  - **Category**: `unspecified-high`
  - **Skills**: []

  **Parallelization**:
  - **Can Run In Parallel**: YES (with Task 5, after Task 3)
  - **Parallel Group**: Wave 2
  - **Blocks**: Task 6
  - **Blocked By**: Task 3

  **References**:

  **Pattern References**:
  - `src/arrangement/deduplicator.py` — Grouping pattern: `group_by_primary_topic()` groups VocabularyItems by topic; follow same style for `group_by_super_category()`
  - `src/arrangement/deduplicator.py:11-24` — `@dataclass(frozen=True, slots=True)` pattern for `GrammarUnitGroup`
  - `src/arrangement/unit_builder.py` — Current unit-building approach (topic-driven) — understand what to replace

  **Documentation References**:
  - Task 1 output — EGP super_category × cefr_level distribution matrix (needed to design consolidation thresholds)
  - `.sisyphus/drafts/coverage-optimization.md` — EGP hierarchy: 20+ super_categories, 90 sub_categories

  **Acceptance Criteria**:

  **TDD:**
- [x] RED: Write test for `group_by_super_category()` — input 10 GrammarItems with 3 super_categories → output 3 GrammarUnitGroups
- [x] RED: Write test for small-category consolidation — super_category with 1 item merges with another
- [x] RED: Write test for large-category splitting — super_category with 20 items at max_grammar=3/lesson → splits into multiple units
- [x] GREEN: Implement GrammarTreeBuilder
- [x] `python -m pytest tests/test_grammar_tree_builder.py -v` → PASS

  **Agent-Executed QA Scenarios:**

  ```
  Scenario: All grammar items assigned to exactly one unit group
    Tool: Bash (pytest)
    Steps:
      1. Run: python -m pytest tests/test_grammar_tree_builder.py -v
      2. Assert: All tests pass
      3. Assert: Test covers — every input item appears in exactly one output group
    Expected Result: Zero dropped items, zero duplicates
    Evidence: pytest output captured

  Scenario: Consolidation handles edge cases
    Tool: Bash (pytest)
    Steps:
      1. Test with input: 1 item in "RARE_CATEGORY", 10 items in "MODALITY"
      2. Assert: RARE_CATEGORY merged with another group (not standalone 1-item unit)
    Expected Result: No single-item units
    Evidence: pytest output captured
  ```

  **Commit**: YES
  - Message: `feat(arrangement): add GrammarTreeBuilder for EGP-based unit grouping`
  - Files: `src/arrangement/grammar_tree_builder.py`, `tests/test_grammar_tree_builder.py`
  - Pre-commit: `python -m pytest tests/ -v`

---

- [x] 5. LevelPlanner Rewrite — Grammar-Driven Dynamic Units

  **What to do**:
  - Rewrite `src/arrangement/level_planner.py` to be grammar-driven:
    1. Input: EGP grammar items for a level + vocabulary items for a level
    2. Unit count = determined by `GrammarTreeBuilder` output (number of unit groups), NOT hardcoded 10-15
    3. Remove vocabulary-driven capacity envelope
    4. New `LevelPlan` includes: grammar_unit_groups, total_grammar_count, vocab_per_unit_estimate, extension_vocab_count
    5. Keep sub-level handling if applicable (A2 includes A2+ items etc.)
  - Remove or bypass the 10-15 unit clamp
  - Keep the CEFR sub-level consolidation logic (e.g., <A1 → A1, A2+ → A2, B1+ → B1, B2+ → B2)

  **Must NOT do**:
  - Remove sub-level consolidation
  - Hardcode new unit count limits
  - Break the `LevelPlan` interface that downstream consumers expect (or update them too)

  **Recommended Agent Profile**:
  - **Category**: `unspecified-high`
  - **Skills**: []

  **Parallelization**:
  - **Can Run In Parallel**: YES (with Task 4, after Task 3)
  - **Parallel Group**: Wave 2
  - **Blocks**: Tasks 6, 8
  - **Blocked By**: Task 3

  **References**:

  **Pattern References**:
  - `src/arrangement/level_planner.py` — Current implementation to rewrite; understand `_choose_unit_count()`, `plan_level()`, `LevelPlan` dataclass
  - `src/models/constants.py` — CEFR level constants and sub-level mapping

  **API/Type References**:
  - Current `LevelPlan` dataclass — fields: level_code, unit_count, core_vocabulary, supplementary_vocabulary, grammar_count, etc. — needs update
  - `GrammarUnitGroup` from Task 4 — the new input that drives unit count

  **Test References**:
  - `tests/test_level_planner.py` — Current tests to rewrite for grammar-driven behavior

  **Acceptance Criteria**:

  **TDD:**
- [x] RED: Write test — B1 level (334 EGP items) produces more units than A1 (112 items)
- [x] RED: Write test — unit count equals number of GrammarUnitGroups from TreeBuilder
- [x] RED: Write test — sub-level consolidation still works (B1+ items included in B1 plan)
- [x] GREEN: Implement rewritten LevelPlanner
- [x] `python -m pytest tests/test_level_planner.py -v` → PASS

  **Agent-Executed QA Scenarios:**

  ```
  Scenario: Dynamic unit count varies by level
    Tool: Bash (pytest)
    Steps:
      1. Run: python -m pytest tests/test_level_planner.py -v -k "dynamic_units"
      2. Assert: B1 unit count > A1 unit count
      3. Assert: No level has exactly 10 units (proving dynamic, not hardcoded)
    Expected Result: Unit counts proportional to grammar quantity
    Evidence: pytest output captured
  ```

  **Commit**: YES
  - Message: `refactor(arrangement): rewrite LevelPlanner for grammar-driven dynamic units`
  - Files: `src/arrangement/level_planner.py`, `tests/test_level_planner.py`
  - Pre-commit: `python -m pytest tests/ -v`

---

- [x] 6. UnitBuilder Rewrite — Grammar-Category Units

  **What to do**:
  - Rewrite `src/arrangement/unit_builder.py`:
    1. Input: `GrammarUnitGroup` list (from TreeBuilder) + vocabulary pool for the level
    2. Each `GrammarUnitGroup` → one `UnitPlan`
    3. Unit title derived from grammar super_category (e.g., "Modality", "Clauses & Linking")
    4. Unit NO LONGER has topic_id — grammar_super_category is the organizing principle
    5. Vocabulary distributed across unit's lessons based on topic rotation (allocated proportionally)
    6. Handle `_consolidate_sparse_units` equivalent — if a grammar group produces a very small unit, merge it
  - Output: `List[UnitPlan]` where each has grammar items + allocated vocabulary + lesson count

  **Must NOT do**:
  - Group units by vocabulary topic (that's the OLD approach)
  - Assign topic at unit level
  - Skip the sparse-unit consolidation

  **Recommended Agent Profile**:
  - **Category**: `unspecified-high`
  - **Skills**: []

  **Parallelization**:
  - **Can Run In Parallel**: YES (with Task 7)
  - **Parallel Group**: Wave 3
  - **Blocks**: Task 8
  - **Blocked By**: Tasks 4, 5

  **References**:

  **Pattern References**:
  - `src/arrangement/unit_builder.py` — Current implementation to rewrite; understand `build_units()`, `UnitPlan` dataclass, `_consolidate_sparse_units()`
  - `src/arrangement/grammar_tree_builder.py` (Task 4) — `GrammarUnitGroup` is the new input

  **API/Type References**:
  - `GrammarUnitGroup` from Task 4
  - `LevelPlan` from Task 5
  - `UnitPlan` — needs redesign: remove topic_id, add grammar_super_category, grammar_items

  **Test References**:
  - `tests/test_unit_builder.py` — Current tests to rewrite

  **Acceptance Criteria**:

  **TDD:**
- [x] RED: Write test — 5 GrammarUnitGroups → 5 UnitPlans, each with correct grammar_super_category
- [x] RED: Write test — every grammar item appears in exactly one unit
- [x] RED: Write test — vocabulary distributed across units (no unit has zero vocab)
- [x] RED: Write test — sparse units consolidated
- [x] GREEN: Implement
- [x] `python -m pytest tests/test_unit_builder.py -v` → PASS

  **Agent-Executed QA Scenarios:**

  ```
  Scenario: All units have grammar category, not topic
    Tool: Bash (pytest)
    Steps:
      1. Run: python -m pytest tests/test_unit_builder.py -v
      2. Assert: Every UnitPlan has grammar_super_category set
      3. Assert: No UnitPlan has topic_id
    Expected Result: Units organized by grammar, not topic
    Evidence: pytest output captured
  ```

  **Commit**: YES
  - Message: `refactor(arrangement): rewrite UnitBuilder for grammar-category-based units`
  - Files: `src/arrangement/unit_builder.py`, `tests/test_unit_builder.py`
  - Pre-commit: `python -m pytest tests/ -v`

---

- [x] 7. LessonBuilder Rewrite — Grammar-First + Topic-Rotating Vocab

  **What to do**:
  - Rewrite `src/arrangement/lesson_builder.py`:
    1. Input: Unit's grammar items + available vocabulary for the level (with topic info)
    2. Grammar assignment FIRST: distribute 1-3 grammar items per lesson (primary axis)
    3. Vocabulary assignment SECOND: for each lesson, select 5-7 vocab items from a ROTATING topic
    4. Topic rotation: cycle through available topics so consecutive lessons use different topics
    5. Each lesson gets a `topic_id` (demoted from unit level)
    6. Track which vocabulary items have been assigned → remaining goes to extension_reading
  - Keep lesson_type concept (introduction, practice, review) if still applicable
  - Preserve constraints: 5-7 vocab/lesson, 1-3 grammar/lesson

  **Must NOT do**:
  - Use semantic matching for vocab selection (level-match + topic-rotation only)
  - Exceed 1-3 grammar or 5-7 vocab per lesson
  - Leave grammar items unassigned (100% coverage required)

  **Recommended Agent Profile**:
  - **Category**: `unspecified-high`
  - **Skills**: []

  **Parallelization**:
  - **Can Run In Parallel**: YES (with Task 6)
  - **Parallel Group**: Wave 3
  - **Blocks**: Task 8
  - **Blocked By**: Task 3

  **References**:

  **Pattern References**:
  - `src/arrangement/lesson_builder.py` — Current implementation to rewrite; understand `build_lessons()`, grammar cursor logic, `LessonPlan` dataclass
  - `src/arrangement/deduplicator.py:group_by_primary_topic()` — Pattern for grouping vocabulary by topic (reuse for topic rotation)

  **API/Type References**:
  - `VocabularyItem` — has `primary_topic` field for rotation
  - `LessonPlan` — needs update: add `topic_id` or `topic` field
  - Enriched `GrammarItem` from Task 3

  **Test References**:
  - `tests/test_lesson_builder.py` — Current tests to rewrite

  **Acceptance Criteria**:

  **TDD:**
- [x] RED: Write test — 9 grammar items, max 3/lesson → 3 lessons, each with 3 grammar items
- [x] RED: Write test — topic rotation: consecutive lessons have different topics
- [x] RED: Write test — vocab constraint: each lesson has 5-7 vocab items
- [x] RED: Write test — all grammar items assigned (zero dropped)
- [x] RED: Write test — returns list of unassigned vocabulary for extension_reading
- [x] GREEN: Implement
- [x] `python -m pytest tests/test_lesson_builder.py -v` → PASS

  **Agent-Executed QA Scenarios:**

  ```
  Scenario: Grammar-first, vocab-second assignment
    Tool: Bash (pytest)
    Steps:
      1. Run: python -m pytest tests/test_lesson_builder.py -v
      2. Assert: Every lesson has 1-3 grammar items
      3. Assert: Every lesson has 5-7 vocab items (where available)
      4. Assert: Topics rotate across consecutive lessons
    Expected Result: Grammar drives lesson structure, vocab fills scenarios
    Evidence: pytest output captured

  Scenario: Unassigned vocab tracked for extension
    Tool: Bash (pytest)
    Steps:
      1. Input: 100 vocab items, 3 lessons × 7 max = 21 capacity
      2. Assert: 21 assigned, 79 returned as unassigned
    Expected Result: Clean separation of core and extension vocabulary
    Evidence: pytest output captured
  ```

  **Commit**: YES
  - Message: `refactor(arrangement): rewrite LessonBuilder for grammar-first + topic-rotating vocab`
  - Files: `src/arrangement/lesson_builder.py`, `tests/test_lesson_builder.py`
  - Pre-commit: `python -m pytest tests/ -v`

---

- [x] 8. Populate.py Orchestrator Rewrite

  **What to do**:
  - Rewrite `src/population/populate.py` `build_payloads()` flow:
    1. Load EGP grammar via `load_egp_grammar()` (new, from Task 3) instead of `load_grammar()` from GSE
    2. Load vocabulary via existing `load_vocabulary()` (unchanged)
    3. For each CEFR level:
       a. Run `GrammarTreeBuilder.build_tree(grammar_items)` → grammar unit groups
       b. Run `LevelPlanner.plan_level(grammar_groups, vocabulary)` → level plan with dynamic unit count
       c. Run `UnitBuilder.build_units(grammar_groups, vocabulary)` → unit plans
       d. Run `LessonBuilder.build_lessons(unit_grammar, vocabulary)` → lesson plans + unassigned vocab
    4. Collect all unassigned vocabulary → write to `extension_reading` table
    5. Remove old `_distribute_grammar()` round-robin function
    6. Update `write_payloads()` to:
       - Write grammar_super_category to `units` table (instead of topic_id)
       - Write topic_id to `lessons` table (demoted from units)
       - Write to `extension_reading` table
       - Use correct FK: `lesson_grammar.egp_grammar_item_id` → `egp_grammar_items.id`
  - Preserve `--apply` / dry-run safety
  - Preserve deterministic ordering
  - Preserve `clear_existing_data()` for fresh repopulation
  - Update `clear_existing_data()` to also clear `extension_reading`

  **Must NOT do**:
  - Remove `--apply` safety flag
  - Break dry-run mode
  - Introduce non-deterministic behavior (no random, no set iteration)
  - Remove GSE grammar loader entirely (keep as dead code or commented, for reference)

  **Recommended Agent Profile**:
  - **Category**: `unspecified-high`
  - **Skills**: [`efa-db`]
    - `efa-db`: May need DB access to test write operations

  **Parallelization**:
  - **Can Run In Parallel**: NO (depends on all algorithm tasks)
  - **Parallel Group**: Wave 3 - after Tasks 5, 6, 7
  - **Blocks**: Tasks 9, 10
  - **Blocked By**: Tasks 2, 5, 6, 7

  **References**:

  **Pattern References**:
  - `src/population/populate.py` — ENTIRE FILE is the reference. Key functions: `build_payloads()` (~line 200-350), `write_payloads()` (~line 400-500), `_distribute_grammar()` (~line 510-520), `clear_existing_data()`, `main()`
  - `src/population/populate.py:28-52` — `_SQL_LOAD_*` patterns for new SQL constants

  **API/Type References**:
  - All new types from Tasks 3-7: enriched `GrammarItem`, `GrammarUnitGroup`, updated `LevelPlan`, `UnitPlan`, `LessonPlan`
  - `extension_reading` table schema from Task 2
  - Updated `units` table (grammar columns) from Task 2
  - Updated `lessons` table (topic_id) from Task 2

  **Test References**:
  - No existing orchestrator tests (populate.py is the CLI entry point) — may need integration test

  **Acceptance Criteria**:

  **Agent-Executed QA Scenarios:**

  ```
  Scenario: Dry-run completes without errors
    Tool: Bash
    Steps:
      1. Run: python -m src.population.populate --dry-run
      2. Assert: Exit code 0
      3. Assert: stdout shows level summaries with unit counts
      4. Assert: No DB writes occurred (dry-run)
    Expected Result: Full pipeline executes in dry-run mode
    Evidence: stdout + exit code captured

  Scenario: Deterministic output
    Tool: Bash
    Steps:
      1. Run: python -m src.population.populate --dry-run > /tmp/run1.txt
      2. Run: python -m src.population.populate --dry-run > /tmp/run2.txt
      3. diff /tmp/run1.txt /tmp/run2.txt
      4. Assert: Files are identical
    Expected Result: Same input → same output
    Evidence: diff output (empty = identical)
  ```

  **Commit**: YES
  - Message: `refactor(populate): rewrite orchestrator for grammar-driven pipeline`
  - Files: `src/population/populate.py`
  - Pre-commit: `python -m pytest tests/ -v`

---

- [x] 9. Verify.py Update — Grammar-Driven Validation

  **What to do**:
  - Update `src/population/verify.py` to validate the new grammar-driven structure:
    1. **EGP 100% coverage check**: Every EGP grammar item appears in at least one lesson
    2. **Dynamic unit count check**: No hardcoded 10-15 expectation
    3. **Grammar-category unit check**: Every unit has a grammar_super_category
    4. **Lesson topic check**: Every lesson has a topic assignment
    5. **Vocab completeness check**: Every vocabulary item is in either a lesson OR extension_reading (zero orphans)
    6. **Extension_reading population check**: Table has entries
    7. **Constraint validation**: 5-7 vocab/lesson, 1-3 grammar/lesson still holds
    8. **Cross-level check**: No grammar item appears in wrong CEFR level
  - Remove old checks that assume vocabulary-driven model (e.g., 10-15 units per level)

  **Must NOT do**:
  - Keep old vocabulary-driven checks that would fail on new model
  - Add checks requiring human verification

  **Recommended Agent Profile**:
  - **Category**: `unspecified-low`
  - **Skills**: [`efa-db`]
    - `efa-db`: Verify queries run against actual DB

  **Parallelization**:
  - **Can Run In Parallel**: NO
  - **Parallel Group**: Wave 3 - after Task 8
  - **Blocks**: Task 10
  - **Blocked By**: Task 8

  **References**:

  **Pattern References**:
  - `src/population/verify.py` — Current verification script to update

  **API/Type References**:
  - `extension_reading` table from Task 2
  - `egp_grammar_items` table
  - Updated `units` and `lessons` tables

  **Acceptance Criteria**:

  **Agent-Executed QA Scenarios:**

  ```
  Scenario: All verification checks defined and callable
    Tool: Bash
    Steps:
      1. Run: python -m src.population.verify --help (or run it)
      2. Assert: Shows check names including "egp_coverage", "vocab_completeness", etc.
    Expected Result: All new checks registered
    Evidence: stdout captured
  ```

  **Commit**: YES
  - Message: `refactor(verify): update validation for grammar-driven model`
  - Files: `src/population/verify.py`
  - Pre-commit: `python -m pytest tests/ -v`

---

- [x] 10. Full Repopulation & Acceptance Verification

  **What to do**:
  - Run the full pipeline against DEV database:
    1. Run migration: `psql -f sql/004_grammar_driven_redesign.sql`
    2. Clear existing data: `python -m src.population.populate --clear --apply`
    3. Repopulate: `python -m src.population.populate --apply`
    4. Verify: `python -m src.population.verify`
  - Run all acceptance checks:
    1. EGP 100% coverage (SQL query)
    2. Dynamic unit counts (query per level)
    3. Vocabulary completeness (lessons + extension_reading = total)
    4. All tests pass
    5. Verify.py passes all checks
  - Document final statistics: units per level, lessons per level, grammar coverage, vocab coverage

  **Must NOT do**:
  - Run against production DB
  - Skip verification steps
  - Accept partial coverage

  **Recommended Agent Profile**:
  - **Category**: `unspecified-high`
  - **Skills**: [`efa-db`]
    - `efa-db`: Full DB access for population and verification

  **Parallelization**:
  - **Can Run In Parallel**: NO (final integration)
  - **Parallel Group**: Final
  - **Blocks**: None
  - **Blocked By**: All previous tasks (8, 9 specifically)

  **References**:

  **Pattern References**:
  - `src/population/populate.py` — CLI entry point with --apply and --dry-run flags
  - `src/population/verify.py` — Verification script

  **Documentation References**:
  - `.sisyphus/notepads/course-arrangement/learnings.md` — Previous population metrics to compare against
  - `.sisyphus/drafts/coverage-optimization.md` — Target metrics

  **Acceptance Criteria**:

  **Agent-Executed QA Scenarios:**

  ```
  Scenario: Full pipeline execution
    Tool: Bash (with efa-db skill for DB access)
    Preconditions: DEV DB accessible, migration applied (Task 2)
    Steps:
      1. Run: python -m src.population.populate --apply
      2. Assert: Exit code 0
      3. Assert: stdout shows population summary per level
    Expected Result: Full population completes
    Evidence: stdout captured

  Scenario: EGP 100% coverage verification
    Tool: Bash (SQL query)
    Steps:
      1. Query: SELECT COUNT(*) as total FROM egp_grammar_items
      2. Query: SELECT COUNT(DISTINCT lg.egp_grammar_item_id) as assigned FROM lesson_grammar lg JOIN egp_grammar_items eg ON lg.egp_grammar_item_id = eg.id
      3. Assert: total = assigned
    Expected Result: 100% EGP grammar coverage
    Evidence: Query results (total = assigned = ~1,239)

  Scenario: Dynamic unit count varies by level
    Tool: Bash (SQL query)
    Steps:
      1. Query: SELECT l.cefr_level, COUNT(u.id) as unit_count FROM levels l JOIN units u ON u.level_id = l.id GROUP BY l.cefr_level ORDER BY l.cefr_level
      2. Assert: B1 has more units than A1
      3. Assert: No level has exactly 10 units (proving dynamic)
    Expected Result: Unit counts proportional to grammar quantity
    Evidence: Query results captured

  Scenario: Vocabulary completeness (zero orphans)
    Tool: Bash (SQL query)
    Steps:
      1. Query: Count vocab items in lessons + extension_reading
      2. Query: Count total available vocab items
      3. Assert: lessons_vocab + extension_reading_vocab = total_available (or close)
    Expected Result: Every vocabulary item accounted for
    Evidence: Query results captured

  Scenario: Verify.py passes all checks
    Tool: Bash
    Steps:
      1. Run: python -m src.population.verify
      2. Assert: Exit code 0
      3. Assert: All checks report PASS
    Expected Result: All verification checks green
    Evidence: verify.py output captured

  Scenario: All tests pass
    Tool: Bash
    Steps:
      1. Run: python -m pytest tests/ -v
      2. Assert: 0 failures
    Expected Result: Full test suite green
    Evidence: pytest output captured
  ```

  **Commit**: YES
  - Message: `feat(course): complete grammar-driven course repopulation`
  - Files: Updated learnings/notepads with final statistics
  - Pre-commit: `python -m pytest tests/ -v`

---

## Commit Strategy

| After Task | Message | Key Files | Verification |
|------------|---------|-----------|--------------|
| 1 | `docs(phase0): document EGP data validation findings` | learnings.md | N/A (read-only) |
| 2 | `feat(schema): add grammar-driven redesign migration (004)` | sql/004_*.sql | pytest |
| 3 | `feat(models): enrich GrammarItem with EGP fields and add EGP loader` | lesson_builder.py, populate.py | pytest |
| 4 | `feat(arrangement): add GrammarTreeBuilder for EGP-based unit grouping` | grammar_tree_builder.py | pytest |
| 5 | `refactor(arrangement): rewrite LevelPlanner for grammar-driven dynamic units` | level_planner.py | pytest |
| 6 | `refactor(arrangement): rewrite UnitBuilder for grammar-category-based units` | unit_builder.py | pytest |
| 7 | `refactor(arrangement): rewrite LessonBuilder for grammar-first + topic-rotating vocab` | lesson_builder.py | pytest |
| 8 | `refactor(populate): rewrite orchestrator for grammar-driven pipeline` | populate.py | pytest + dry-run |
| 9 | `refactor(verify): update validation for grammar-driven model` | verify.py | pytest |
| 10 | `feat(course): complete grammar-driven course repopulation` | DB populated | pytest + verify.py + SQL |

---

## Success Criteria

### Verification Commands
```bash
# All tests pass
python -m pytest tests/ -v  # Expected: 0 failures

# Dry-run works
python -m src.population.populate --dry-run  # Expected: exit 0, shows level summaries

# Full population
python -m src.population.populate --apply  # Expected: exit 0

# Verification script
python -m src.population.verify  # Expected: all checks PASS

# EGP 100% coverage
python -c "
import psycopg2, os
conn = psycopg2.connect(host='111.229.142.51', port=5432, dbname='efa_dev_db', user='myuser', password='12345678zWD..')
cur = conn.cursor()
cur.execute('SELECT COUNT(*) FROM egp_grammar_items')
total = cur.fetchone()[0]
cur.execute('SELECT COUNT(DISTINCT egp_grammar_item_id) FROM lesson_grammar lg JOIN egp_grammar_items eg ON lg.egp_grammar_item_id = eg.id')
assigned = cur.fetchone()[0]
assert assigned == total, f'FAIL: {assigned}/{total}'
print(f'EGP Coverage: {assigned}/{total} (100%)')
conn.close()
"

# Determinism check
python -m src.population.populate --dry-run > /tmp/run1.txt 2>&1
python -m src.population.populate --dry-run > /tmp/run2.txt 2>&1
diff /tmp/run1.txt /tmp/run2.txt  # Expected: identical
```

### Final Checklist
- [x] All "Must Have" present (100% EGP coverage, dynamic units, extension_reading, TDD, deterministic)
- [x] All "Must NOT Have" absent (no NLP, no hardcoded units, no new deps, no YL/SSGL)
- [x] All tests pass (`python -m pytest tests/ -v`)
- [x] EGP 100% coverage verified via SQL
- [x] Every vocab item in lessons OR extension_reading
- [x] verify.py passes all checks
- [x] Dry-run and apply modes both work
- [x] Deterministic output confirmed
