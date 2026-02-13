# Phase 4: Course Optimization — Vocabulary System, Enhanced Lessons & Learner Paths

## TL;DR

> **Quick Summary**: Complete the EFA English course system with 6 sub-projects: rebuild lesson vocabulary using a constraint-based scoring algorithm, populate the vocabulary pool for spaced repetition, create reading content schema, establish English course entity, define 2 learner paths, and add new lesson types (Practice, Task, Assessment, Project).
> 
> **Deliverables**:
> - Rebuilt `lesson_vocabulary` with scenario-coherent vocab (3-5 new + 2-3 review per lesson)
> - Populated `vocabulary_pool` from unused GSE vocabulary
> - New `reading_content` table schema (no content generation)
> - New `english_courses` table linking to modules
> - 2 curriculum paths: "Speak for life" + "Grammar for tests"
> - New lesson rows: Practice, Task, Assessment, Project types
> - Fixed `user_vocabulary_mastery` UUID/INTEGER type mismatch
> - Updated `verify.py` for new constraints
> - Updated `lesson_summaries.key_vocabulary` for redistributed vocab
> 
> **Estimated Effort**: XL
> **Parallel Execution**: YES - 5 waves
> **Critical Path**: Task 1 (Schema) → Task 4 (verify.py) → Task 5 (Vocab Algorithm) → Task 7 (Rebuild) → Task 9 (New Lessons) → Task 12 (Paths)

---

## Context

### Original Request
Complete Phase 4 of the EFA English course system — the final phase covering vocabulary redistribution, vocabulary pool population, extension reading content, English course entity, multiple learner paths, and enhanced lesson types.

### Interview Summary
**Key Discussions**:
- User chose ALL 6 sub-projects in a single phase — no deferral
- lesson_vocabulary gets COMPLETE REBUILD (delete all 5017 rows, regenerate with new algorithm)
- Enhanced lesson types implemented as NEW LESSON ROWS in DB (not just metadata)
- Reading content: schema + structure ONLY (no article generation in Phase 4)
- 2 learner paths: "Speak for life" (scenario-first) + "Grammar for tests" (form-first)
- English course entity: NEW TABLE separate from existing `courses` (which has Go/Flutter/go-zero)
- user_vocabulary_mastery UUID bug: fix with ALTER COLUMN

**Research Findings (Oracle)**:
- Vocabulary scoring: `0.45*scenario_relevance + 0.25*utility + 0.20*teachability + 0.10*coverage_bonus`
- MMR-style diversity: `pick = argmax_w [ λ*score(w) - (1-λ)*max_sim(w, selected) ]`, λ≈0.75
- 6-stage spaced repetition ladder: same lesson → +1d → +3d → +7d → +21d → +60d
- 6 lesson types: Learn, Practice, Task, Review, Assessment, Project
- C2 vocabulary pool is very thin (only 39 unused GL words after lesson assignments)

### Metis Review
**Identified Gaps** (addressed):
- **C2 vocabulary starvation**: Only 39 unused GL words at C2 → Special handling: include C1-high words in C2 pool, reduce diversity thresholds, document as known limitation
- **lesson_summaries staleness**: After vocab redistribution, `key_vocabulary` field will be wrong → Added Task 8 to regenerate `key_vocabulary` for affected lessons
- **verify.py will break**: Adding new lesson types breaks existing 5-7 lessons/unit and 5-7 vocab/lesson checks → Update verify.py BEFORE adding new lessons (Task 4)
- **lesson_vocabulary DELETE is irreversible**: Must backup first → Backup table creation is first DB operation (Task 1)
- **evp_word_sense_id never populated**: Current data has 0 values → New algorithm uses gse_vocabulary_id only, matching current behavior
- **modules has no course FK**: Need ALTER TABLE modules ADD COLUMN → Nullable FK, backfill after creation (Task 3)
- **New lesson types don't get vocabulary**: Practice/Task/Assessment/Project lessons have NO vocab assignments → verify.py updated to only check learning lessons for vocab counts

**Defaults Applied** (from Metis open questions):
- vocabulary_pool: ALL unused GL vocabulary goes to pool (not curated subset) — C2 gets special treatment including C1-high words
- New lessons per unit: 1 Practice + 1 Task per unit = 230 new lessons; Assessment/Project at module level = ~96 new lessons; total ~326 new lessons → total ~1073
- Learner paths: POPULATE both paths (schema + data)
- extension_reading table: KEEP AS-IS — new `reading_content` table is separate
- New lesson types don't need vocabulary assignments (only learning + review lessons have vocab)
- Python algorithm populates `gse_vocabulary_id` ONLY (not `evp_word_sense_id`) — matching current behavior

---

## Work Objectives

### Core Objective
Transform the EFA English course from a grammar-first structure with random vocabulary into a scenario-coherent, multi-path curriculum with spaced repetition vocabulary support and enhanced lesson types.

### Concrete Deliverables
- SQL migration: `sql/009_phase4_schema.sql` (all new tables + ALTER statements)
- Python module: `src/vocabulary/` (new vocab redistribution algorithm)
- Python module: `src/population/vocab_rebuild.py` (lesson_vocabulary rebuild script)
- Python module: `src/population/enhanced_lessons.py` (new lesson rows generator)
- Python module: `src/population/learner_paths.py` (path population script)
- Updated: `src/population/verify.py` (new checks for Phase 4 constraints)
- Populated tables: `vocabulary_pool`, `english_courses`, `reading_content` (schema only), `curriculum_paths`, `path_nodes`, `lesson_variants`
- Rebuilt: `lesson_vocabulary` (5017 → ~4700-5500 rows with is_new TRUE/FALSE split)
- New: ~326 lesson rows (Practice, Task, Assessment, Project types)
- Updated: `lesson_summaries.key_vocabulary` for redistributed vocab

### Definition of Done
- [x] `python -m src.population.verify` exits with code 0 (all checks pass)
- [x] `lesson_vocabulary` has both `is_new=TRUE` and `is_new=FALSE` rows
- [x] Every learning lesson has 3-5 new vocab (1-3 for C2) + 2-3 review vocab (3-5 for C2)
- [x] `vocabulary_pool` has rows for all 6 CEFR levels
- [x] `english_courses` has 1 row linking to all 48 modules
- [x] 2 `curriculum_paths` exist with path_nodes covering all units
- [x] `reading_content` table exists (empty, schema-only)
- [x] New lesson types (practice, task, assessment, project) exist in `lessons` table
- [x] `user_vocabulary_mastery.gse_vocabulary_id` and `evp_word_sense_id` are UUID type
- [x] `lesson_vocabulary_backup_phase3` backup table exists with 5017 rows

### Must Have
- Backup of lesson_vocabulary BEFORE any deletes
- `--dry-run` / `--apply` flag on all write scripts
- Transaction + rollback on error for all DB writes
- C2 special-case handling in vocabulary algorithm
- Review words reference vocab from earlier lessons in same CEFR level
- All new Python code uses existing patterns (dataclasses, connection.py, execute_values)

### Must NOT Have (Guardrails)
- **DO NOT** generate actual reading passage content (schema only for `reading_content`)
- **DO NOT** modify `lesson_grammar` table or grammar assignments
- **DO NOT** touch `user_course_progress`, `user_lesson_completions`, or `user_adaptive_events`
- **DO NOT** modify existing `courses` table (it's for programming courses)
- **DO NOT** implement spaced repetition scheduling logic (vocabulary_pool is data only; scheduling is app-layer)
- **DO NOT** drop or rename the existing `extension_reading` table
- **DO NOT** delete lesson_vocabulary until new algorithm dry-run succeeds
- **DO NOT** assign vocabulary to Practice/Task/Assessment/Project lesson types
- **DO NOT** create a new Python package/framework — extend existing `src/` structure
- **DO NOT** generate lesson_summaries for new lesson types (Practice/Task/etc.) — only update `key_vocabulary` for existing learning lessons

---

## Verification Strategy

> **UNIVERSAL RULE: ZERO HUMAN INTERVENTION**
>
> ALL verification is executed by the agent using tools (psql via Docker, Python scripts, bash commands).
> No acceptance criteria require human action.

### Test Decision
- **Infrastructure exists**: YES (pytest, 214 tests)
- **Automated tests**: YES (Tests-after) — new Python modules get unit tests
- **Framework**: pytest (existing)

### Agent-Executed QA Scenarios (MANDATORY — ALL tasks)

Every task includes verification via:
- **DB operations**: `docker run --rm -e PGPASSWORD='12345678zWD..' postgres:16-alpine psql -h 111.229.142.51 -U myuser -d efa_dev_db -c "<SQL>"`
- **Python scripts**: `python -m src.population.verify`, `python -m pytest tests/`
- **Python CLI**: `python -m src.population.vocab_rebuild --dry-run`

---

## Execution Strategy

### Parallel Execution Waves

```
Wave 1 (Start Immediately):
├── Task 1: Schema migration — new tables, ALTER, backup [no dependencies]
└── Task 2: Vocabulary redistribution algorithm (Python code) [no dependencies]

Wave 2 (After Wave 1):
├── Task 3: English course entity population [depends: Task 1]
├── Task 4: Update verify.py for Phase 4 constraints [depends: Task 1]
└── Task 5: Vocabulary scoring + selection algorithm (core logic) [depends: Task 2]

Wave 3 (After Wave 2):
├── Task 6: Populate vocabulary_pool [depends: Task 1, Task 5]
├── Task 7: Execute lesson_vocabulary rebuild [depends: Task 4, Task 5]
└── Task 8: Update lesson_summaries.key_vocabulary [depends: Task 7]

Wave 4 (After Wave 3):
├── Task 9: Generate new lesson rows (Practice, Task, Assessment, Project) [depends: Task 4, Task 7]
├── Task 10: Generate lesson_summaries for new lessons [depends: Task 9]
└── Task 11: Populate reading_content schema validation [depends: Task 1]

Wave 5 (After Wave 4):
├── Task 12: Define and populate 2 learner paths [depends: Task 9]
├── Task 13: Final integrity verification [depends: ALL]
└── Task 14: Run full test suite and verify.py [depends: ALL]

Critical Path: Task 1 → Task 4 → Task 5 → Task 7 → Task 9 → Task 12 → Task 13
Parallel Speedup: ~35% faster than sequential
```

### Dependency Matrix

| Task | Depends On | Blocks | Can Parallelize With |
|------|------------|--------|---------------------|
| 1 | None | 3, 4, 6, 7, 11 | 2 |
| 2 | None | 5 | 1 |
| 3 | 1 | 13 | 4, 5 |
| 4 | 1 | 7, 9 | 3, 5 |
| 5 | 2 | 6, 7 | 3, 4 |
| 6 | 1, 5 | 13 | 7 |
| 7 | 4, 5 | 8, 9 | 6 |
| 8 | 7 | 13 | 9, 11 |
| 9 | 4, 7 | 10, 12 | 8, 11 |
| 10 | 9 | 13 | 11, 12 |
| 11 | 1 | 13 | 8, 9, 10 |
| 12 | 9 | 13 | 10 |
| 13 | ALL | None | None (final) |
| 14 | ALL | None | 13 |

### Agent Dispatch Summary

| Wave | Tasks | Recommended Agents |
|------|-------|-------------------|
| 1 | 1, 2 | task(category="unspecified-high", load_skills=["efa-db"]) |
| 2 | 3, 4, 5 | dispatch parallel after Wave 1 completes |
| 3 | 6, 7, 8 | sequential within wave (7→8), parallel (6 ∥ 7) |
| 4 | 9, 10, 11 | dispatch parallel after Wave 3 completes |
| 5 | 12, 13, 14 | final integration and verification |

---

## TODOs

---

- [x] 1. Schema Migration: New Tables, ALTER Statements, and Backup

  **What to do**:
  - Create SQL migration file `sql/009_phase4_schema.sql` with ALL Phase 4 schema changes
  - Execute migration against efa_dev_db
  - Specific DDL:
    1. `CREATE TABLE lesson_vocabulary_backup_phase3 AS SELECT * FROM lesson_vocabulary` (FIRST operation)
    2. `ALTER TABLE user_vocabulary_mastery ALTER COLUMN gse_vocabulary_id TYPE uuid USING gse_vocabulary_id::text::uuid` (fix bug — table has 0 rows so safe)
    3. `ALTER TABLE user_vocabulary_mastery ALTER COLUMN evp_word_sense_id TYPE uuid USING evp_word_sense_id::text::uuid`
    4. `CREATE TABLE english_courses (id uuid DEFAULT gen_random_uuid() PRIMARY KEY, name varchar(255) NOT NULL, description text, cefr_level_range varchar(20), created_at timestamptz DEFAULT now(), updated_at timestamptz DEFAULT now())`
    5. `ALTER TABLE modules ADD COLUMN english_course_id uuid REFERENCES english_courses(id)` (nullable FK)
    6. `CREATE TABLE reading_content (id uuid DEFAULT gen_random_uuid() PRIMARY KEY, lesson_id integer REFERENCES lessons(id), unit_id integer REFERENCES units(id), cefr_level_id integer REFERENCES cefr_levels(id), title varchar(500), content_text text, word_count integer, topic_id uuid REFERENCES topics(id), difficulty_score numeric(5,2), source_type varchar(50) DEFAULT 'generated', created_at timestamptz DEFAULT now())`
    7. `CREATE TABLE curriculum_paths (id uuid DEFAULT gen_random_uuid() PRIMARY KEY, name varchar(255) NOT NULL, slug varchar(100) UNIQUE NOT NULL, description text, focus_type varchar(50) NOT NULL, created_at timestamptz DEFAULT now())`
    8. `CREATE TABLE path_nodes (id uuid DEFAULT gen_random_uuid() PRIMARY KEY, path_id uuid REFERENCES curriculum_paths(id) NOT NULL, lesson_id integer REFERENCES lessons(id), unit_id integer REFERENCES units(id), module_id integer REFERENCES modules(id), node_type varchar(50) NOT NULL, order_index integer NOT NULL, is_optional boolean DEFAULT false, created_at timestamptz DEFAULT now())`
    9. `CREATE TABLE lesson_variants (id uuid DEFAULT gen_random_uuid() PRIMARY KEY, lesson_id integer REFERENCES lessons(id) NOT NULL, path_id uuid REFERENCES curriculum_paths(id) NOT NULL, variant_type varchar(50) NOT NULL, practice_focus varchar(100), description text, created_at timestamptz DEFAULT now(), UNIQUE(lesson_id, path_id))`

  **Must NOT do**:
  - DO NOT drop or rename any existing tables
  - DO NOT modify the `courses` table
  - DO NOT add NOT NULL constraints to `modules.english_course_id` (needs to be nullable for backfill)

  **Recommended Agent Profile**:
  - **Category**: `unspecified-high`
    - Reason: Database schema migration with multiple interconnected DDL statements, requires careful ordering
  - **Skills**: [`efa-db`]
    - `efa-db`: Required for PostgreSQL connection details, Docker-based psql execution, and safety protocols
  - **Skills Evaluated but Omitted**:
    - `playwright`: No browser interaction needed
    - `frontend-ui-ux`: No UI work

  **Parallelization**:
  - **Can Run In Parallel**: YES
  - **Parallel Group**: Wave 1 (with Task 2)
  - **Blocks**: Tasks 3, 4, 6, 7, 11
  - **Blocked By**: None (can start immediately)

  **References**:

  **Pattern References**:
  - `sql/003_course_structure_tables.sql` — Existing table creation pattern (UUID PKs, timestamptz defaults, FK conventions)
  - `sql/008_user_progress_tables_plan_alignment.sql` — Most recent migration, shows ALTER TABLE pattern
  - `sql/007_user_progress_tables.sql` — user_vocabulary_mastery original creation (see the UUID/INTEGER bug)

  **API/Type References**:
  - `src/db/connection.py` — Database connection function used by all scripts
  - DB connection: `docker run --rm -e PGPASSWORD='12345678zWD..' postgres:16-alpine psql -h 111.229.142.51 -U myuser -d efa_dev_db`

  **Documentation References**:
  - Phase 3 plan `.sisyphus/plans/course-restructure.md` — Established naming conventions and FK patterns

  **WHY Each Reference Matters**:
  - `sql/003_course_structure_tables.sql`: Copy the UUID PK + gen_random_uuid() + timestamptz pattern for all new tables
  - `sql/007_user_progress_tables.sql`: See the original bug — `gse_vocabulary_id integer` and `evp_word_sense_id integer` should be `uuid`
  - `sql/008_user_progress_tables_plan_alignment.sql`: Follow the ALTER TABLE convention for modifying existing tables

  **Acceptance Criteria**:

  **Agent-Executed QA Scenarios:**

  ```
  Scenario: Backup table created with correct row count
    Tool: Bash (psql via Docker)
    Preconditions: lesson_vocabulary has 5017 rows
    Steps:
      1. Run: docker run --rm -e PGPASSWORD='12345678zWD..' postgres:16-alpine psql -h 111.229.142.51 -U myuser -d efa_dev_db -c "SELECT COUNT(*) FROM lesson_vocabulary_backup_phase3;"
      2. Assert: count = 5017
    Expected Result: Backup table exists with all original rows
    Evidence: psql output captured

  Scenario: UUID bug fixed in user_vocabulary_mastery
    Tool: Bash (psql via Docker)
    Preconditions: Migration executed
    Steps:
      1. Run: SELECT column_name, data_type FROM information_schema.columns WHERE table_name='user_vocabulary_mastery' AND column_name IN ('gse_vocabulary_id','evp_word_sense_id');
      2. Assert: both return data_type = 'uuid'
    Expected Result: Both columns are now UUID type
    Evidence: psql output captured

  Scenario: All new tables exist with correct columns
    Tool: Bash (psql via Docker)
    Steps:
      1. Run: SELECT table_name FROM information_schema.tables WHERE table_schema='public' AND table_name IN ('english_courses','reading_content','curriculum_paths','path_nodes','lesson_variants','lesson_vocabulary_backup_phase3');
      2. Assert: 6 tables returned
      3. Run: SELECT column_name FROM information_schema.columns WHERE table_name='english_courses' ORDER BY ordinal_position;
      4. Assert: columns include id, name, description, cefr_level_range, created_at, updated_at
      5. Run: SELECT column_name FROM information_schema.columns WHERE table_name='modules' AND column_name='english_course_id';
      6. Assert: 1 row returned (nullable FK column added)
    Expected Result: All 6 tables exist, modules has new FK column
    Evidence: psql output captured

  Scenario: reading_content table has correct FK structure
    Tool: Bash (psql via Docker)
    Steps:
      1. Run: SELECT tc.constraint_name, kcu.column_name, ccu.table_name AS foreign_table FROM information_schema.table_constraints tc JOIN information_schema.key_column_usage kcu ON tc.constraint_name = kcu.constraint_name JOIN information_schema.constraint_column_usage ccu ON tc.constraint_name = ccu.constraint_name WHERE tc.table_name = 'reading_content' AND tc.constraint_type = 'FOREIGN KEY';
      2. Assert: FKs to lessons, units, cefr_levels, topics exist
    Expected Result: All foreign keys correctly established
    Evidence: psql output captured
  ```

  **Commit**: YES
  - Message: `feat(schema): add Phase 4 tables — english_courses, reading_content, curriculum_paths, path_nodes, lesson_variants + fix UUID bug`
  - Files: `sql/009_phase4_schema.sql`
  - Pre-commit: Verify all tables exist via psql

---

- [x] 2. Build Vocabulary Redistribution Algorithm (Python Core Logic)

  **What to do**:
  - Create new Python module `src/vocabulary/` with:
    - `src/vocabulary/__init__.py`
    - `src/vocabulary/scorer.py` — Vocabulary scoring functions
    - `src/vocabulary/selector.py` — MMR-style diversity selection
    - `src/vocabulary/redistributor.py` — Main orchestrator
  - Implement scoring formula: `0.45*scenario_relevance + 0.25*utility + 0.20*teachability + 0.10*coverage_bonus`
    - `scenario_relevance`: Match vocab topic to lesson/unit topic (exact=1.0, related=0.5, unrelated=0.1)
    - `utility`: Based on GSE score — higher utility for core-range words within CEFR level
    - `teachability`: Prefer concrete nouns/verbs early, abstract later; shorter words first at lower levels
    - `coverage_bonus`: Small bonus for underrepresented topics to ensure breadth
  - Implement MMR-style diversity selection:
    - `pick = argmax_w [ λ*score(w) - (1-λ)*max_sim(w, selected) ]`, λ=0.75
    - Similarity based on topic overlap + word form similarity
  - Implement per-lesson vocabulary selection:
    - **New vocab**: Select 3-5 words per lesson (1-3 for C2) from unused pool within CEFR level
    - **Review vocab**: Select 2-3 words per lesson (3-5 for C2) from words introduced in earlier lessons
    - Review scheduling: prioritize words due for spaced repetition (introduced N lessons ago)
  - C2 special handling:
    - Reduced new vocab quota (1-3 instead of 3-5)
    - Increased review quota (3-5 instead of 2-3)
    - Include C1-high GSE words (score 76-84) in C2 candidate pool when C2 pool exhausted
    - Lower diversity threshold (λ=0.60 for C2)
  - Track `introduced_in_lesson_id` globally — a word is "new" only the FIRST time it appears
  - Use `VocabularyItem` dataclass from `src/arrangement/deduplicator.py`
  - Follow existing code patterns: frozen dataclasses, type hints, docstrings
  - Write unit tests in `tests/test_vocabulary/` covering:
    - Scoring formula with known inputs/outputs
    - MMR selection picks diverse candidates
    - C2 special case reduces new, increases review
    - Review words only come from earlier lessons
    - No duplicate vocab within a lesson

  **Must NOT do**:
  - DO NOT write to database (this task is Python logic only)
  - DO NOT import or modify `lesson_builder.py` (that's the old algorithm)
  - DO NOT implement spaced repetition scheduling (just use lesson distance for review selection)

  **Recommended Agent Profile**:
  - **Category**: `ultrabrain`
    - Reason: Complex algorithm with mathematical scoring, MMR diversity, constraint satisfaction, and C2 edge cases — requires careful logic
  - **Skills**: []
    - No special skills needed — pure Python algorithmic work
  - **Skills Evaluated but Omitted**:
    - `efa-db`: No database interaction in this task (algorithm only)

  **Parallelization**:
  - **Can Run In Parallel**: YES
  - **Parallel Group**: Wave 1 (with Task 1)
  - **Blocks**: Task 5
  - **Blocked By**: None (can start immediately)

  **References**:

  **Pattern References**:
  - `src/arrangement/deduplicator.py:11-25` — `VocabularyItem` dataclass (the vocab data model to reuse)
  - `src/arrangement/lesson_builder.py:16-60` — `GrammarItem`, `LessonPlan`, `LessonBuildResult` dataclasses (follow this frozen dataclass pattern)
  - `src/arrangement/lesson_builder.py:44-60` — `LessonBuilder.__init__` (follow the min/max configurable parameters pattern)
  - `src/models/cefr.py:14-25` — `GSE_CEFR_MAPPING` (CEFR level ranges and sort order)

  **API/Type References**:
  - `src/arrangement/deduplicator.py:VocabularyItem` — Fields: sense_id, word, primary_topic, topics, gse, sub_level
  - `src/models/topic.py` — Topic model for scenario relevance matching

  **Test References**:
  - `tests/` directory structure — Follow existing test file naming pattern

  **WHY Each Reference Matters**:
  - `deduplicator.py:VocabularyItem`: This IS the vocab data structure — scoring functions receive these as input
  - `lesson_builder.py`: Copy the frozen dataclass + configurable min/max pattern for the new `VocabAssignment` result type
  - `cefr.py:GSE_CEFR_MAPPING`: Use GSE score ranges to implement the `utility` scoring component

  **Acceptance Criteria**:

- [x] `src/vocabulary/scorer.py` exists with `score_vocabulary(word, lesson_context) -> float`
- [x] `src/vocabulary/selector.py` exists with `select_diverse(candidates, n, lambda_param) -> list`
- [x] `src/vocabulary/redistributor.py` exists with `redistribute(lessons, vocab_pool, config) -> list[LessonVocabAssignment]`
- [x] `pytest tests/test_vocabulary/` → PASS (≥10 tests, 0 failures)

  **Agent-Executed QA Scenarios:**

  ```
  Scenario: Scoring formula produces expected values
    Tool: Bash (Python)
    Preconditions: src/vocabulary/scorer.py exists
    Steps:
      1. Run: python -c "from src.vocabulary.scorer import score_vocabulary; ..."
         with a known vocab item and lesson context
      2. Assert: score is within expected range [0.0, 1.0]
      3. Assert: high scenario_relevance word scores > low relevance word
    Expected Result: Scoring is deterministic and correctly weighted
    Evidence: Python output captured

  Scenario: MMR selector picks diverse candidates
    Tool: Bash (Python)
    Steps:
      1. Create 10 candidates: 5 from topic "Travel", 5 from topic "Food"
      2. Run select_diverse(candidates, n=4, lambda_param=0.75)
      3. Assert: result contains words from BOTH topics (not all from one)
    Expected Result: Diversity selection prevents topic clustering
    Evidence: Python output captured

  Scenario: C2 special case enforces reduced quotas
    Tool: Bash (Python)
    Steps:
      1. Configure redistributor for C2 level
      2. Run with 10 available C2 words
      3. Assert: new_count ≤ 3, review_count ≥ 3
    Expected Result: C2 lessons have fewer new words, more review
    Evidence: Python output captured

  Scenario: All unit tests pass
    Tool: Bash (pytest)
    Steps:
      1. Run: python -m pytest tests/test_vocabulary/ -v
      2. Assert: exit code 0
      3. Assert: ≥10 tests passed
    Expected Result: All vocabulary algorithm tests green
    Evidence: pytest output captured
  ```

  **Commit**: YES
  - Message: `feat(vocab): add constraint-based vocabulary redistribution algorithm with MMR diversity selection`
  - Files: `src/vocabulary/__init__.py`, `src/vocabulary/scorer.py`, `src/vocabulary/selector.py`, `src/vocabulary/redistributor.py`, `tests/test_vocabulary/`
  - Pre-commit: `python -m pytest tests/test_vocabulary/`

---

- [x] 3. Populate English Course Entity

  **What to do**:
  - Insert 1 row into `english_courses`: "EFA English Course" covering A1-C2
  - Update all 48 `modules` rows: SET `english_course_id` = the new course UUID
  - Can be done via SQL script or added to `src/population/` as a small populate function
  - Prefer SQL migration addendum to `sql/009_phase4_schema.sql` or separate `sql/010_phase4_data_english_course.sql`

  **Must NOT do**:
  - DO NOT modify the existing `courses` table
  - DO NOT add any user tracking to this table (pure content container)

  **Recommended Agent Profile**:
  - **Category**: `quick`
    - Reason: Single INSERT + 1 UPDATE statement — trivial data population
  - **Skills**: [`efa-db`]
    - `efa-db`: Required for PostgreSQL connection and write approval protocol

  **Parallelization**:
  - **Can Run In Parallel**: YES
  - **Parallel Group**: Wave 2 (with Tasks 4, 5)
  - **Blocks**: Task 13
  - **Blocked By**: Task 1 (english_courses table must exist)

  **References**:

  **Pattern References**:
  - `sql/003_course_structure_tables.sql` — INSERT pattern for initial data population
  - `src/population/populate.py:447-588` — write_payloads() pattern: transaction + rollback on error

  **API/Type References**:
  - DB: `modules` table has 48 rows, all need `english_course_id` backfill

  **WHY Each Reference Matters**:
  - `sql/003_course_structure_tables.sql`: Follow the same INSERT + UUID generation pattern
  - `populate.py:write_payloads()`: If using Python instead of raw SQL, follow this transaction pattern

  **Acceptance Criteria**:

  **Agent-Executed QA Scenarios:**

  ```
  Scenario: English course entity exists and links to all modules
    Tool: Bash (psql via Docker)
    Steps:
      1. Run: SELECT id, name, cefr_level_range FROM english_courses;
      2. Assert: 1 row with name containing 'English' and cefr_level_range = 'A1-C2'
      3. Run: SELECT COUNT(*) FROM modules WHERE english_course_id IS NOT NULL;
      4. Assert: 48
      5. Run: SELECT COUNT(*) FROM modules WHERE english_course_id IS NULL;
      6. Assert: 0
    Expected Result: All 48 modules linked to the English course
    Evidence: psql output captured
  ```

  **Commit**: YES (groups with Task 1 if SQL)
  - Message: `feat(course): create English course entity and link all 48 modules`
  - Files: `sql/010_phase4_data_english_course.sql`

---

- [x] 4. Update verify.py for Phase 4 Constraints

  **What to do**:
  - Modify `src/population/verify.py` to handle new Phase 4 reality:
    1. **Update `check_unit_lesson_counts`**: Accept units with >7 lessons (new types add Practice+Task per unit). Change threshold to allow up to 10+ lessons per unit. Or filter by `lesson_type IN ('learning','review')` to keep the 5-7 check only for those types.
    2. **Update `check_lesson_vocab_counts`**: Only check `lesson_type='learning'` lessons for 5-7 vocab (currently checks ALL lessons). New lesson types (practice, task, assessment, project) have NO vocab assignments.
    3. **Update `check_lesson_grammar_counts`**: Only check `lesson_type='learning'` lessons for 1-3 grammar items. New types may not have grammar.
    4. **Add new check `check_vocab_new_review_split`**: Verify every learning lesson has BOTH `is_new=TRUE` and `is_new=FALSE` vocab rows. Enforce: non-C2 gets 3-5 new + 2-3 review; C2 gets 1-3 new + 3-5 review.
    5. **Add new check `check_review_vocab_from_earlier`**: Verify all `is_new=FALSE` vocab items in a lesson reference words that were `is_new=TRUE` in an earlier lesson within the same CEFR level.
    6. **Add new check `check_english_course_linked`**: Verify 1 english_courses row exists and all 48 modules are linked.
    7. **Add new check `check_curriculum_paths`**: Verify 2 curriculum_paths exist with path_nodes.
    8. **Update `check_vocab_pool_populated`**: Already exists (line 303) but currently the pool is empty and check passes vacuously — make it require >0 rows per level.
  - Register all new checks in `ALL_CHECKS` list (line 292)
  - Run `python -m pytest tests/` to ensure no regressions in existing 214 tests

  **Must NOT do**:
  - DO NOT change the read-only nature of verify.py (SELECT only, no writes)
  - DO NOT remove any existing checks — only modify thresholds and add new ones
  - DO NOT add more than 5 new checks (keep it maintainable)

  **Recommended Agent Profile**:
  - **Category**: `unspecified-high`
    - Reason: Modifying validation logic requires understanding all existing checks and their SQL, plus adding complex new checks (review-from-earlier is particularly tricky)
  - **Skills**: [`efa-db`]
    - `efa-db`: Need to test verification queries against live DB

  **Parallelization**:
  - **Can Run In Parallel**: YES
  - **Parallel Group**: Wave 2 (with Tasks 3, 5)
  - **Blocks**: Tasks 7, 9
  - **Blocked By**: Task 1 (new tables must exist for new checks)

  **References**:

  **Pattern References**:
  - `src/population/verify.py:1-305` — ENTIRE FILE is the reference. Follow the exact pattern: SQL constant → check function → ALL_CHECKS registration
  - `src/population/verify.py:292-305` — `ALL_CHECKS` list registration pattern
  - `src/population/verify.py:34-38` — `_SQL_LESSON_VOCAB_COUNTS` query (needs `WHERE l.lesson_type='learning'` filter)
  - `src/population/verify.py:27-32` — `_SQL_UNIT_LESSON_COUNTS` query (needs adjusted thresholds)

  **API/Type References**:
  - `src/population/verify.py:CheckResult` dataclass — name:str, passed:bool, detail:str

  **WHY Each Reference Matters**:
  - The ENTIRE verify.py file must be understood because modifications to existing check SQL must preserve the existing logic while relaxing constraints for new lesson types
  - `ALL_CHECKS` list is where new checks get registered — missing registration means checks don't run

  **Acceptance Criteria**:

- [x] Modified checks only validate learning/review lessons for vocab/grammar counts
- [x] 4-5 new check functions added to verify.py
- [x] All new checks registered in `ALL_CHECKS`
- [x] `python -m pytest tests/` → PASS (0 regressions)

  **Agent-Executed QA Scenarios:**

  ```
  Scenario: verify.py runs without errors on current DB state
    Tool: Bash (Python)
    Preconditions: Phase 4 schema migration applied (Task 1)
    Steps:
      1. Run: python -m src.population.verify
      2. Capture output
      3. Assert: No Python exceptions (exit code 0 or expected check failures)
      4. Note which checks fail (expected: vocab_new_review_split will fail until Task 7)
    Expected Result: Script runs, reports check results cleanly
    Evidence: Python output captured

  Scenario: Existing tests still pass
    Tool: Bash (pytest)
    Steps:
      1. Run: python -m pytest tests/ -v
      2. Assert: exit code 0
      3. Assert: ≥214 tests passed
    Expected Result: No regressions from verify.py modifications
    Evidence: pytest output captured
  ```

  **Commit**: YES
  - Message: `refactor(verify): update verification checks for Phase 4 lesson types and add new vocab/path checks`
  - Files: `src/population/verify.py`
  - Pre-commit: `python -m pytest tests/`

---

- [x] 5. Integrate Vocabulary Algorithm with DB Data Loading

  **What to do**:
  - Create `src/population/vocab_rebuild.py` — the CLI script that connects the algorithm (Task 2) with DB data
  - Implement data loading from DB:
    - Load all `gse_vocabulary` rows (41,402 words) → convert to `VocabularyItem` dataclass
    - Load all `lessons` with their unit/module/CEFR level context
    - Load all `lesson_grammar` to understand per-lesson grammar context
    - Load `topics` for scenario relevance matching
  - Implement the full pipeline:
    1. Load data from DB
    2. Group lessons by CEFR level
    3. For each CEFR level, run the redistribution algorithm from Task 2
    4. Output: list of `(lesson_id, gse_vocabulary_id, sort_order, is_new)` tuples
  - Support `--dry-run` mode: print summary statistics without writing to DB
  - Support `--apply` mode: execute writes (with user approval required per efa-db protocol)
  - Support `--level` filter: redistribute only a specific CEFR level (for testing/debugging)
  - Follow `populate.py:447-588` write pattern (transaction + rollback)
  - Print per-level summary: new_count, review_count, total, unique_words_used

  **Must NOT do**:
  - DO NOT actually delete/insert data in this task (that's Task 7)
  - DO NOT modify the algorithm from Task 2 — only wrap it with DB I/O

  **Recommended Agent Profile**:
  - **Category**: `unspecified-high`
    - Reason: Database integration layer connecting algorithm to production data — needs careful SQL queries and data transformation
  - **Skills**: [`efa-db`]
    - `efa-db`: Required for database connection and data loading

  **Parallelization**:
  - **Can Run In Parallel**: YES
  - **Parallel Group**: Wave 2 (with Tasks 3, 4)
  - **Blocks**: Tasks 6, 7
  - **Blocked By**: Task 2 (algorithm must exist first)

  **References**:

  **Pattern References**:
  - `src/population/populate.py:447-588` — `write_payloads()` function: transaction + rollback + execute_values pattern
  - `src/population/populate.py:593-600` — `print_summary()` function: follow this summary output pattern
  - `src/db/connection.py` — `get_connection()` and `close_connection()` functions for DB access
  - `src/arrangement/lesson_builder.py:44-60` — How existing code configures per-level parameters

  **API/Type References**:
  - `src/vocabulary/redistributor.py` (from Task 2) — Main `redistribute()` function signature
  - `src/arrangement/deduplicator.py:VocabularyItem` — Input data model

  **WHY Each Reference Matters**:
  - `populate.py:write_payloads()`: CRITICAL — the `--apply` write path MUST follow the exact same transaction+rollback pattern
  - `db/connection.py`: Use the same connection function for consistency
  - `lesson_builder.py`: Reference for how per-CEFR-level configuration was done in the original algorithm

  **Acceptance Criteria**:

- [x] `python -m src.population.vocab_rebuild --dry-run` runs without errors
- [x] Dry-run output shows per-CEFR-level statistics
- [x] `--level A1` flag filters to only A1 lessons
- [x] Total proposed new vocab assignments: 3-5 per learning lesson (1-3 for C2)
- [x] Total proposed review vocab: 2-3 per learning lesson (3-5 for C2)

  **Agent-Executed QA Scenarios:**

  ```
  Scenario: Dry-run produces valid distribution summary
    Tool: Bash (Python)
    Preconditions: Task 1 schema applied, Task 2 algorithm exists
    Steps:
      1. Run: python -m src.population.vocab_rebuild --dry-run
      2. Capture output
      3. Assert: output shows statistics for all 6 CEFR levels
      4. Assert: A1 new vocab per lesson is 3-5
      5. Assert: C2 new vocab per lesson is 1-3
      6. Assert: no Python exceptions
    Expected Result: Valid distribution summary printed
    Evidence: Full stdout captured

  Scenario: Level filter works correctly
    Tool: Bash (Python)
    Steps:
      1. Run: python -m src.population.vocab_rebuild --dry-run --level A1
      2. Assert: output only shows A1 statistics
      3. Assert: no other CEFR levels in output
    Expected Result: Level filter restricts processing
    Evidence: stdout captured

  Scenario: Review words reference earlier lessons
    Tool: Bash (Python)
    Steps:
      1. Run: python -m src.population.vocab_rebuild --dry-run --level A1
      2. Parse output for review word assignments
      3. Assert: every review word's introduced_in_lesson has sort_order < current lesson sort_order
    Expected Result: Review words always from earlier in curriculum
    Evidence: stdout captured
  ```

  **Commit**: YES
  - Message: `feat(vocab): add DB integration layer for vocabulary redistribution with dry-run/apply modes`
  - Files: `src/population/vocab_rebuild.py`
  - Pre-commit: `python -m src.population.vocab_rebuild --dry-run`

---

- [x] 6. Populate vocabulary_pool Table

  **What to do**:
  - Populate `vocabulary_pool` from unused GSE vocabulary:
    - Query all `gse_vocabulary` where `audience_type = 'GL'` AND `id NOT IN (SELECT gse_vocabulary_id FROM lesson_vocabulary)`
    - Note: Run AFTER Task 7 rebuilds lesson_vocabulary, so "unused" is relative to new assignments
    - OR: Run using current lesson_vocabulary, then update after rebuild
    - **Decision**: Run AFTER Task 7 (Wave 3) so pool reflects the new redistribution
  - For each unused vocab word:
    - Map to `cefr_level_id` via CEFR level
    - Map to `topic_id` via topic relationship
    - Set `pool_type = 'supplementary'`
    - Set `gse_score` from GSE data
  - C2 special handling:
    - Include C1-high words (GSE score 76-84) with `pool_type = 'cross_level_supplement'` in C2 pool
    - Document the thin C2 pool (expected ~39 GL-only words) as known limitation
  - Can be implemented as SQL INSERT...SELECT or Python script
  - Support `--dry-run` / `--apply` modes

  **Must NOT do**:
  - DO NOT implement spaced repetition scheduling logic
  - DO NOT add non-GL audience words (except C1-high for C2 supplement)

  **Recommended Agent Profile**:
  - **Category**: `unspecified-low`
    - Reason: Primarily a SQL INSERT...SELECT with some data transformation — moderate complexity
  - **Skills**: [`efa-db`]
    - `efa-db`: Required for database writes

  **Parallelization**:
  - **Can Run In Parallel**: YES (with Task 7, but ideally after Task 7)
  - **Parallel Group**: Wave 3 (with Tasks 7, 8)
  - **Blocks**: Task 13
  - **Blocked By**: Tasks 1 (table exists), 5 (algorithm integrated — need to know which words are "used")

  **References**:

  **Pattern References**:
  - `src/population/populate.py:540-556` — Existing vocab_pool insertion code (uses execute_values)
  - `sql/003_course_structure_tables.sql` — vocabulary_pool table definition

  **API/Type References**:
  - DB: `vocabulary_pool` schema: id, cefr_level_id, topic_id, gse_vocabulary_id, evp_word_sense_id, pool_type, gse_score
  - DB: `gse_vocabulary` has ~41,402 rows with audience_type and cefr columns

  **WHY Each Reference Matters**:
  - `populate.py:540-556`: Follow the EXACT same execute_values pattern for bulk insert
  - vocabulary_pool schema: Understand required columns to populate

  **Acceptance Criteria**:

  **Agent-Executed QA Scenarios:**

  ```
  Scenario: vocabulary_pool populated for all CEFR levels
    Tool: Bash (psql via Docker)
    Steps:
      1. Run: SELECT cl.code, COUNT(vp.id) FROM cefr_levels cl LEFT JOIN vocabulary_pool vp ON vp.cefr_level_id = cl.id GROUP BY cl.code, cl.sort_order ORDER BY cl.sort_order;
      2. Assert: all 6 CEFR levels have > 0 rows
      3. Assert: total rows > 25000 (majority of unused GL vocab)
    Expected Result: Pool populated with unused vocabulary per level
    Evidence: psql output captured

  Scenario: C2 pool includes cross-level supplement
    Tool: Bash (psql via Docker)
    Steps:
      1. Run: SELECT pool_type, COUNT(*) FROM vocabulary_pool vp JOIN cefr_levels cl ON cl.id = vp.cefr_level_id WHERE cl.code = 'C2' GROUP BY pool_type;
      2. Assert: 'cross_level_supplement' type exists with > 0 rows
      3. Assert: 'supplementary' type has ~39 rows (thin C2 GL pool)
    Expected Result: C2 has both native and cross-level pool entries
    Evidence: psql output captured

  Scenario: No GL-excluded words in pool
    Tool: Bash (psql via Docker)
    Steps:
      1. Run: SELECT COUNT(*) FROM vocabulary_pool vp JOIN gse_vocabulary gv ON vp.gse_vocabulary_id = gv.id WHERE gv.audience_type != 'GL' AND vp.pool_type = 'supplementary';
      2. Assert: 0 rows
    Expected Result: Only GL audience words in supplementary pool
    Evidence: psql output captured
  ```

  **Commit**: YES
  - Message: `feat(vocab): populate vocabulary_pool with unused GSE vocabulary including C2 cross-level supplement`
  - Files: `src/population/vocab_pool.py` or SQL script
  - Pre-commit: psql verification queries

---

- [x] 7. Execute lesson_vocabulary Complete Rebuild

  **What to do**:
  - This is the CRITICAL task — delete all 5017 rows and insert new redistributed vocabulary
  - Implementation:
    1. Verify backup exists: `SELECT COUNT(*) FROM lesson_vocabulary_backup_phase3` → must be 5017
    2. Run `python -m src.population.vocab_rebuild --dry-run` one final time to verify output
    3. Run `python -m src.population.vocab_rebuild --apply` which:
       a. Begins transaction
       b. `DELETE FROM lesson_vocabulary` (removes all 5017 rows)
       c. INSERT new rows with `execute_values` (expected: ~4700-5500 rows)
       d. Verify constraints: 3-5 new + 2-3 review per learning lesson (1-3 new + 3-5 review for C2)
       e. Commit if all checks pass, rollback if any fail
  - After successful write, run verification queries:
    - `is_new` split: both TRUE and FALSE rows exist
    - Per-lesson counts within range
    - No duplicate vocab in same lesson
    - Review words reference earlier lessons' vocabulary

  **Must NOT do**:
  - DO NOT proceed without verifying backup table has 5017 rows
  - DO NOT commit if any per-lesson count violates constraints
  - DO NOT modify `lesson_grammar` in any way

  **Recommended Agent Profile**:
  - **Category**: `deep`
    - Reason: High-stakes data destruction + recreation. Requires careful verification at every step. A wrong commit is very costly.
  - **Skills**: [`efa-db`]
    - `efa-db`: Database write operations with safety protocols

  **Parallelization**:
  - **Can Run In Parallel**: NO (sequential — critical data operation)
  - **Parallel Group**: Wave 3 (sequential)
  - **Blocks**: Tasks 8, 9
  - **Blocked By**: Tasks 4 (verify.py updated), 5 (algorithm integrated with DB)

  **References**:

  **Pattern References**:
  - `src/population/populate.py:503-517` — Existing lesson_vocabulary insert pattern with execute_values
  - `src/population/populate.py:583-588` — Transaction commit/rollback pattern
  - `src/population/vocab_rebuild.py` (from Task 5) — The script to execute

  **API/Type References**:
  - DB: `lesson_vocabulary` schema: id (serial), lesson_id (int FK), gse_vocabulary_id (uuid), evp_word_sense_id (uuid nullable), sort_order (int), is_new (boolean)
  - DB: UNIQUE constraints: `(lesson_id, evp_word_sense_id)` and `(lesson_id, gse_vocabulary_id)`

  **WHY Each Reference Matters**:
  - `populate.py:503-517`: The exact INSERT format to follow for lesson_vocabulary
  - `populate.py:583-588`: The transaction pattern that MUST be used for the DELETE+INSERT atomic operation

  **Acceptance Criteria**:

  **Agent-Executed QA Scenarios:**

  ```
  Scenario: Backup verified before deletion
    Tool: Bash (psql via Docker)
    Steps:
      1. Run: SELECT COUNT(*) FROM lesson_vocabulary_backup_phase3;
      2. Assert: 5017
    Expected Result: Backup intact before proceeding
    Evidence: psql output

  Scenario: lesson_vocabulary rebuilt with correct distribution
    Tool: Bash (psql via Docker)
    Preconditions: vocab_rebuild --apply has been run
    Steps:
      1. Run: SELECT is_new, COUNT(*) FROM lesson_vocabulary GROUP BY is_new;
      2. Assert: TRUE count > 0 AND FALSE count > 0
      3. Run: SELECT l.id, cl.code, COUNT(*) FILTER (WHERE lv.is_new) as new_ct, COUNT(*) FILTER (WHERE NOT lv.is_new) as review_ct FROM lessons l JOIN lesson_vocabulary lv ON lv.lesson_id = l.id JOIN units u ON u.id = l.unit_id JOIN cefr_levels cl ON cl.id = u.cefr_level_id WHERE l.lesson_type = 'learning' GROUP BY l.id, cl.code HAVING (cl.code != 'C2' AND (COUNT(*) FILTER (WHERE lv.is_new) < 3 OR COUNT(*) FILTER (WHERE lv.is_new) > 5)) OR (cl.code = 'C2' AND (COUNT(*) FILTER (WHERE lv.is_new) < 1 OR COUNT(*) FILTER (WHERE lv.is_new) > 3));
      4. Assert: 0 rows (no violations)
    Expected Result: All learning lessons within new/review count bounds
    Evidence: psql output captured

  Scenario: No duplicate vocabulary within lessons
    Tool: Bash (psql via Docker)
    Steps:
      1. Run: SELECT lesson_id, gse_vocabulary_id, COUNT(*) FROM lesson_vocabulary GROUP BY 1,2 HAVING COUNT(*) > 1;
      2. Assert: 0 rows
    Expected Result: Zero duplicate vocab assignments
    Evidence: psql output captured

  Scenario: Review vocab references earlier introductions
    Tool: Bash (psql via Docker)
    Steps:
      1. Run a complex query joining review vocab (is_new=FALSE) to their first introduction (is_new=TRUE) and checking lesson sort_order
      2. Assert: all review words have an earlier introduction in the same CEFR level
    Expected Result: No review word appears before its introduction
    Evidence: psql output captured

  Scenario: Total row count is reasonable
    Tool: Bash (psql via Docker)
    Steps:
      1. Run: SELECT COUNT(*) FROM lesson_vocabulary;
      2. Assert: count between 3500 and 6000 (reasonable range for 632 learning lessons × 5-8 vocab each)
    Expected Result: Total within expected range
    Evidence: psql output captured
  ```

  **Commit**: YES
  - Message: `feat(vocab): execute complete lesson_vocabulary rebuild with scenario-coherent redistribution`
  - Files: N/A (DB operation via script)
  - Pre-commit: All verification queries pass

---

- [x] 8. Update lesson_summaries.key_vocabulary for Redistributed Vocab

  **What to do**:
  - After lesson_vocabulary rebuild (Task 7), the `key_vocabulary` text field in `lesson_summaries` references the OLD vocabulary assignments
  - Update `lesson_summaries.key_vocabulary` for all 632 learning lessons:
    - Query the NEW lesson_vocabulary for each lesson
    - Join to `gse_vocabulary` to get word text
    - Generate new `key_vocabulary` string (comma-separated list of new words for the lesson)
  - Only update `key_vocabulary` column — leave all other columns untouched
  - Can be done via SQL UPDATE...FROM or Python script
  - Support `--dry-run` / `--apply` modes

  **Must NOT do**:
  - DO NOT regenerate the full lesson_summaries content (only the key_vocabulary field)
  - DO NOT touch lesson_summaries for review lessons (they don't have vocab)
  - DO NOT create new lesson_summaries rows (that's Task 10)

  **Recommended Agent Profile**:
  - **Category**: `quick`
    - Reason: Single UPDATE query joining lesson_vocabulary → gse_vocabulary → lesson_summaries
  - **Skills**: [`efa-db`]
    - `efa-db`: Database write operation

  **Parallelization**:
  - **Can Run In Parallel**: YES
  - **Parallel Group**: Wave 3 (with Task 9, after Task 7)
  - **Blocks**: Task 13
  - **Blocked By**: Task 7 (lesson_vocabulary must be rebuilt first)

  **References**:

  **Pattern References**:
  - `src/population/populate.py:447-588` — write pattern with transaction
  - DB: `lesson_summaries` has `key_vocabulary` text column

  **WHY Each Reference Matters**:
  - Need to understand lesson_summaries schema to know which column to update and what format the key_vocabulary text uses

  **Acceptance Criteria**:

  **Agent-Executed QA Scenarios:**

  ```
  Scenario: key_vocabulary updated for learning lessons
    Tool: Bash (psql via Docker)
    Steps:
      1. Run: SELECT ls.lesson_id, ls.key_vocabulary, l.lesson_type FROM lesson_summaries ls JOIN lessons l ON l.id = ls.lesson_id WHERE l.lesson_type = 'learning' LIMIT 5;
      2. Assert: key_vocabulary is non-empty for all learning lessons
      3. Run: Compare a sample lesson's key_vocabulary against its lesson_vocabulary words
      4. Assert: key_vocabulary matches the new vocab assignments
    Expected Result: key_vocabulary reflects redistributed vocab
    Evidence: psql output captured
  ```

  **Commit**: YES (groups with Task 7)
  - Message: `fix(summaries): update lesson_summaries.key_vocabulary to match redistributed vocabulary`
  - Files: SQL script or Python script

---

- [x] 9. Generate New Lesson Rows (Practice, Task, Assessment, Project)

  **What to do**:
  - Create new lesson rows in the `lessons` table for enhanced lesson types:
    - **Per unit (115 units)**: 1 Practice lesson + 1 Task lesson = 230 new lessons
    - **Per module (48 modules)**: 1 Assessment lesson + 1 Project lesson = 96 new lessons
    - Total: ~326 new lessons (747 existing + 326 = ~1073)
  - Implementation:
    1. Create `src/population/enhanced_lessons.py` script
    2. For each unit, INSERT Practice lesson (sort_order after last learning lesson, before review)
    3. For each unit, INSERT Task lesson (sort_order after Practice, before review)
    4. For each module, find its last unit, INSERT Assessment lesson in that unit
    5. For each module, INSERT Project lesson after Assessment
    6. Set `lesson_type` appropriately: 'practice', 'task', 'assessment', 'project'
    7. Set `topic_id` matching the unit's topic
    8. Generate descriptive titles: "Practice: [Unit Theme] — [Grammar Focus]", "Task: [Scenario]", etc.
  - Lesson sort_order within unit:
    - Learning lessons: 1-N (existing, unchanged)
    - Practice: N+1
    - Task: N+2
    - Review: N+3 (existing review lesson, UPDATE sort_order to shift)
    - Assessment/Project: at module boundary
  - Support `--dry-run` / `--apply` modes

  **Must NOT do**:
  - DO NOT assign vocabulary to new lesson types
  - DO NOT assign grammar items to new lesson types
  - DO NOT modify existing learning or review lesson rows (only adjust review sort_order)
  - DO NOT generate actual content for these lessons (just the row with title/type)

  **Recommended Agent Profile**:
  - **Category**: `unspecified-high`
    - Reason: Complex data generation with sort_order management, module-boundary logic, and title generation
  - **Skills**: [`efa-db`]
    - `efa-db`: Database operations

  **Parallelization**:
  - **Can Run In Parallel**: YES
  - **Parallel Group**: Wave 4 (with Tasks 10, 11)
  - **Blocks**: Tasks 10, 12
  - **Blocked By**: Tasks 4 (verify.py updated), 7 (vocab rebuild complete)

  **References**:

  **Pattern References**:
  - `src/population/populate.py:477-501` — Lesson INSERT pattern with RETURNING id
  - `src/arrangement/lesson_builder.py:28-41` — LessonPlan dataclass structure

  **API/Type References**:
  - DB: `lessons` schema: id (serial), unit_id (int FK), title (varchar), description (text), sort_order (int), lesson_type (varchar), topic_id (uuid FK)
  - DB: `modules` table — module_id on units for grouping

  **Documentation References**:
  - `docs/course-restructure/module-taxonomy.md` — 48 modules with unit mapping (use for title generation context)

  **WHY Each Reference Matters**:
  - `populate.py:477-501`: The exact INSERT pattern with RETURNING id for lesson creation
  - `module-taxonomy.md`: Provides the module/unit/theme context needed for generating descriptive titles

  **Acceptance Criteria**:

  **Agent-Executed QA Scenarios:**

  ```
  Scenario: New lesson types created with correct counts
    Tool: Bash (psql via Docker)
    Steps:
      1. Run: SELECT lesson_type, COUNT(*) FROM lessons GROUP BY lesson_type ORDER BY lesson_type;
      2. Assert: 'learning' = 632, 'review' = 115, 'practice' ≈ 115, 'task' ≈ 115, 'assessment' ≈ 48, 'project' ≈ 48
      3. Run: SELECT COUNT(*) FROM lessons;
      4. Assert: > 1000
    Expected Result: ~326 new lessons, total ~1073
    Evidence: psql output captured

  Scenario: Sort order is correct within units
    Tool: Bash (psql via Docker)
    Steps:
      1. Run: SELECT u.id, l.sort_order, l.lesson_type, l.title FROM lessons l JOIN units u ON u.id = l.unit_id WHERE u.id = (SELECT MIN(id) FROM units) ORDER BY l.sort_order;
      2. Assert: learning lessons come first, then practice, then task, then review
      3. Assert: no duplicate sort_orders within the unit
    Expected Result: Correct lesson ordering within each unit
    Evidence: psql output captured

  Scenario: New lessons have descriptive titles
    Tool: Bash (psql via Docker)
    Steps:
      1. Run: SELECT lesson_type, title FROM lessons WHERE lesson_type IN ('practice','task','assessment','project') LIMIT 10;
      2. Assert: titles start with "Practice:", "Task:", "Assessment:", or "Project:"
      3. Assert: titles are descriptive (not just "Practice 1")
    Expected Result: Meaningful titles for all new lesson types
    Evidence: psql output captured
  ```

  **Commit**: YES
  - Message: `feat(lessons): add Practice, Task, Assessment, and Project lesson types (~326 new lessons)`
  - Files: `src/population/enhanced_lessons.py`
  - Pre-commit: psql verification queries

---

- [x] 10. Generate lesson_summaries for New Lessons

  **What to do**:
  - Create `lesson_summaries` rows for all ~326 new lessons from Task 9
  - Each new lesson_summary should follow the existing format but adapted for the lesson type:
    - **Practice**: Focus on skills practiced, grammar patterns drilled, scenarios used
    - **Task**: Focus on real-world task description, communication goal, output expected
    - **Assessment**: Focus on what's being assessed, format (quiz/test/portfolio), skills measured
    - **Project**: Focus on project description, deliverable, skills integrated
  - The `lesson_type` column in `lesson_summaries` should match the lesson's type
  - Bilingual format (EN + CN) matching existing summaries
  - Can generate via SQL template + manual enrichment, or Python script with templates
  - Support `--dry-run` / `--apply` modes

  **Must NOT do**:
  - DO NOT modify existing 747 lesson_summaries (those are already done, except key_vocabulary update in Task 8)
  - DO NOT generate actual lesson content (just the summary/description)

  **Recommended Agent Profile**:
  - **Category**: `unspecified-high`
    - Reason: Generating ~326 bilingual summaries requires understanding lesson context and creating meaningful descriptions
  - **Skills**: [`efa-db`]
    - `efa-db`: Database write operations

  **Parallelization**:
  - **Can Run In Parallel**: YES
  - **Parallel Group**: Wave 4 (with Task 9 sequentially, then parallel with 11, 12)
  - **Blocks**: Task 13
  - **Blocked By**: Task 9 (new lessons must exist first)

  **References**:

  **Pattern References**:
  - DB: `lesson_summaries` existing rows — query a few to understand the exact format and columns
  - Phase 3 plan `.sisyphus/plans/course-restructure.md` — Tasks 15-19 describe how original summaries were generated

  **WHY Each Reference Matters**:
  - Existing lesson_summaries format must be matched exactly for consistency
  - Phase 3 plan documents the summary generation approach that should be followed

  **Acceptance Criteria**:

  **Agent-Executed QA Scenarios:**

  ```
  Scenario: All lessons have summaries
    Tool: Bash (psql via Docker)
    Steps:
      1. Run: SELECT l.lesson_type, COUNT(l.id) as lessons, COUNT(ls.id) as summaries FROM lessons l LEFT JOIN lesson_summaries ls ON ls.lesson_id = l.id GROUP BY l.lesson_type;
      2. Assert: lessons = summaries for every lesson_type
    Expected Result: 1:1 mapping between lessons and summaries
    Evidence: psql output captured

  Scenario: New summaries have correct format
    Tool: Bash (psql via Docker)
    Steps:
      1. Run: SELECT ls.lesson_type, ls.summary_en, ls.summary_cn FROM lesson_summaries ls WHERE ls.lesson_type IN ('practice','task','assessment','project') LIMIT 4;
      2. Assert: summary_en is non-empty for all rows
      3. Assert: summary_cn is non-empty for all rows (bilingual)
    Expected Result: Bilingual summaries for all new types
    Evidence: psql output captured
  ```

  **Commit**: YES
  - Message: `feat(summaries): generate bilingual lesson_summaries for new Practice/Task/Assessment/Project lessons`
  - Files: Python script or SQL
  - Pre-commit: psql verification

---

- [x] 11. Validate reading_content Schema (No Data Population)

  **What to do**:
  - Verify the `reading_content` table created in Task 1 has correct schema
  - Add appropriate indexes:
    - `CREATE INDEX idx_reading_content_lesson_id ON reading_content(lesson_id)`
    - `CREATE INDEX idx_reading_content_cefr_level ON reading_content(cefr_level_id)`
    - `CREATE INDEX idx_reading_content_unit_id ON reading_content(unit_id)`
  - Add a SQL comment documenting the table's purpose and relationship to `extension_reading`:
    - `COMMENT ON TABLE reading_content IS 'Actual reading passages for lessons. Separate from extension_reading (which is a vocabulary mapping table).'`
  - Verify no data rows exist (schema-only in Phase 4)
  - Document expected word count ranges per CEFR level in the SQL migration comments:
    - A1-A2: 80-200, B1: 200-400, B2: 500-900, C1: 900-1600, C2: 1200-2500

  **Must NOT do**:
  - DO NOT insert any reading content
  - DO NOT modify the `extension_reading` table

  **Recommended Agent Profile**:
  - **Category**: `quick`
    - Reason: Simple index creation + schema validation — trivial task
  - **Skills**: [`efa-db`]
    - `efa-db`: Database DDL operations

  **Parallelization**:
  - **Can Run In Parallel**: YES
  - **Parallel Group**: Wave 4 (with Tasks 9, 10)
  - **Blocks**: Task 13
  - **Blocked By**: Task 1 (table must exist)

  **References**:

  **Pattern References**:
  - `sql/003_course_structure_tables.sql` — Index creation patterns

  **Acceptance Criteria**:

  **Agent-Executed QA Scenarios:**

  ```
  Scenario: reading_content has correct indexes
    Tool: Bash (psql via Docker)
    Steps:
      1. Run: SELECT indexname FROM pg_indexes WHERE tablename = 'reading_content';
      2. Assert: indexes on lesson_id, cefr_level_id, unit_id exist
      3. Run: SELECT COUNT(*) FROM reading_content;
      4. Assert: 0 (schema only)
    Expected Result: Schema with indexes, zero data
    Evidence: psql output captured
  ```

  **Commit**: YES (groups with Task 1 or separate)
  - Message: `feat(schema): add indexes and documentation to reading_content table`
  - Files: SQL addendum

---

- [x] 12. Define and Populate 2 Learner Paths

  **What to do**:
  - Create `src/population/learner_paths.py` script
  - Insert 2 curriculum paths:
    1. **"Speak for Life"** (slug: `speak-for-life`, focus_type: `scenario-first`)
       - Prioritizes communicative scenarios, real-world tasks
       - Module/unit ordering: topic-driven (group related scenarios together)
       - Practice lessons focus on fluency, conversation, role-play
    2. **"Grammar for Tests"** (slug: `grammar-for-tests`, focus_type: `form-first`)
       - Prioritizes grammar accuracy, test preparation
       - Module/unit ordering: grammar-complexity driven (simpler structures first)
       - Practice lessons focus on accuracy, gap-fill, error correction
  - For each path, create `path_nodes`:
    - One node per module (48 per path, different ordering)
    - One node per unit (115 per path, different ordering within modules)
    - One node per lesson (~1073 per path, same order within units — only module/unit order differs)
  - For Practice and Task lessons, create `lesson_variants`:
    - Each Practice/Task lesson gets 2 variants (one per path)
    - Variant describes the focus: "fluency drill" vs "accuracy drill", "scenario roleplay" vs "grammar exercise"
  - Shared content principle: 80-90% of lessons are the SAME lesson_id referenced by both paths. Only Practice/Task variants differ.
  - Support `--dry-run` / `--apply` modes

  **Must NOT do**:
  - DO NOT duplicate lesson rows — paths point to the same lesson_id
  - DO NOT create actual lesson content for variants (just metadata describing the focus)
  - DO NOT modify existing lesson order within units

  **Recommended Agent Profile**:
  - **Category**: `unspecified-high`
    - Reason: Complex data generation with path ordering logic, variant creation for ~230 lessons, and module resequencing
  - **Skills**: [`efa-db`]
    - `efa-db`: Database operations

  **Parallelization**:
  - **Can Run In Parallel**: YES
  - **Parallel Group**: Wave 5 (after Task 9)
  - **Blocks**: Task 13
  - **Blocked By**: Task 9 (new lesson rows must exist for Practice/Task variants)

  **References**:

  **Pattern References**:
  - `src/population/populate.py:447-588` — write_payloads() transaction pattern
  - `docs/course-restructure/module-taxonomy.md` — Module/unit structure for path ordering decisions

  **API/Type References**:
  - DB: `curriculum_paths` schema: id, name, slug, description, focus_type, created_at
  - DB: `path_nodes` schema: id, path_id, lesson_id, unit_id, module_id, node_type, order_index, is_optional, created_at
  - DB: `lesson_variants` schema: id, lesson_id, path_id, variant_type, practice_focus, description, created_at

  **WHY Each Reference Matters**:
  - `module-taxonomy.md`: Defines the 48 modules and their themes — needed to decide different ordering for the 2 paths
  - `populate.py`: Transaction pattern for safe multi-table writes

  **Acceptance Criteria**:

  **Agent-Executed QA Scenarios:**

  ```
  Scenario: 2 curriculum paths exist
    Tool: Bash (psql via Docker)
    Steps:
      1. Run: SELECT name, slug, focus_type FROM curriculum_paths ORDER BY name;
      2. Assert: 2 rows: "Grammar for Tests" (form-first) and "Speak for Life" (scenario-first)
    Expected Result: Both paths created with correct metadata
    Evidence: psql output captured

  Scenario: Both paths have complete node coverage
    Tool: Bash (psql via Docker)
    Steps:
      1. Run: SELECT cp.name, COUNT(pn.id) as node_count FROM curriculum_paths cp LEFT JOIN path_nodes pn ON pn.path_id = cp.id GROUP BY cp.name;
      2. Assert: both paths have node_count > 0
      3. Run: SELECT cp.name, pn.node_type, COUNT(*) FROM curriculum_paths cp JOIN path_nodes pn ON pn.path_id = cp.id GROUP BY cp.name, pn.node_type ORDER BY cp.name, pn.node_type;
      4. Assert: both paths have module, unit, and lesson nodes
    Expected Result: Full node coverage for both paths
    Evidence: psql output captured

  Scenario: Paths have different module ordering
    Tool: Bash (psql via Docker)
    Steps:
      1. Run: SELECT cp.name, pn.module_id, pn.order_index FROM curriculum_paths cp JOIN path_nodes pn ON pn.path_id = cp.id WHERE pn.node_type = 'module' ORDER BY cp.name, pn.order_index LIMIT 20;
      2. Assert: order_index sequences differ between the 2 paths
    Expected Result: Paths represent different learning journeys
    Evidence: psql output captured

  Scenario: Practice/Task lessons have variants for both paths
    Tool: Bash (psql via Docker)
    Steps:
      1. Run: SELECT l.lesson_type, COUNT(DISTINCT lv.id) as variant_count FROM lessons l JOIN lesson_variants lv ON lv.lesson_id = l.id WHERE l.lesson_type IN ('practice','task') GROUP BY l.lesson_type;
      2. Assert: each type has ~2x the lesson count (2 variants per lesson)
      3. Run: SELECT cp.name, lv.variant_type, COUNT(*) FROM lesson_variants lv JOIN curriculum_paths cp ON cp.id = lv.path_id GROUP BY cp.name, lv.variant_type;
      4. Assert: both paths have variants
    Expected Result: Each Practice/Task lesson has variants for both paths
    Evidence: psql output captured
  ```

  **Commit**: YES
  - Message: `feat(paths): create 2 learner paths with module resequencing and practice/task variants`
  - Files: `src/population/learner_paths.py`
  - Pre-commit: psql verification queries

---

- [x] 13. Final Integrity Verification

  **What to do**:
  - Run comprehensive verification of ALL Phase 4 deliverables:
    1. `python -m src.population.verify` → exit code 0 (all checks pass)
    2. `python -m pytest tests/` → all tests pass (including new vocab algorithm tests)
    3. Run a comprehensive SQL verification script covering ALL acceptance criteria from Tasks 1-12
  - Create verification report as console output showing:
    - Table row counts (before/after comparison)
    - lesson_vocabulary distribution by CEFR level
    - vocabulary_pool coverage by CEFR level
    - New lesson counts by type
    - Path node counts by path
    - All constraint checks pass/fail

  **Must NOT do**:
  - DO NOT modify any data — read-only verification only

  **Recommended Agent Profile**:
  - **Category**: `unspecified-low`
    - Reason: Running existing verification tools and SQL queries — no new code
  - **Skills**: [`efa-db`]
    - `efa-db`: Database read operations

  **Parallelization**:
  - **Can Run In Parallel**: YES (with Task 14)
  - **Parallel Group**: Wave 5 (final)
  - **Blocks**: None (final)
  - **Blocked By**: ALL previous tasks

  **References**:

  **Pattern References**:
  - `src/population/verify.py` — Main verification script
  - All acceptance criteria from Tasks 1-12

  **Acceptance Criteria**:

  **Agent-Executed QA Scenarios:**

  ```
  Scenario: Full verify.py passes
    Tool: Bash (Python)
    Steps:
      1. Run: python -m src.population.verify
      2. Assert: exit code 0
      3. Assert: ALL checks show PASS
    Expected Result: Complete verification success
    Evidence: Full output captured

  Scenario: Comprehensive DB state report
    Tool: Bash (psql via Docker)
    Steps:
      1. Run: SELECT 'lessons' as tbl, COUNT(*) FROM lessons UNION ALL SELECT 'lesson_vocabulary', COUNT(*) FROM lesson_vocabulary UNION ALL SELECT 'lesson_summaries', COUNT(*) FROM lesson_summaries UNION ALL SELECT 'vocabulary_pool', COUNT(*) FROM vocabulary_pool UNION ALL SELECT 'english_courses', COUNT(*) FROM english_courses UNION ALL SELECT 'curriculum_paths', COUNT(*) FROM curriculum_paths UNION ALL SELECT 'path_nodes', COUNT(*) FROM path_nodes UNION ALL SELECT 'lesson_variants', COUNT(*) FROM lesson_variants UNION ALL SELECT 'reading_content', COUNT(*) FROM reading_content;
      2. Assert: lessons > 1000, lesson_vocabulary > 3500, vocabulary_pool > 25000, english_courses = 1, curriculum_paths = 2, reading_content = 0
    Expected Result: All tables have expected row counts
    Evidence: psql output captured

  Scenario: All pytest tests pass
    Tool: Bash (pytest)
    Steps:
      1. Run: python -m pytest tests/ -v
      2. Assert: exit code 0
      3. Assert: > 220 tests passed (214 original + new vocab tests)
    Expected Result: Full test suite green
    Evidence: pytest output captured
  ```

  **Commit**: NO (verification only)

---

- [x] 14. Run Full Test Suite and Generate Phase 4 Completion Report

  **What to do**:
  - Run `python -m pytest tests/ -v --tb=short` and capture output
  - Run `python -m src.population.verify` and capture output
  - Generate a Phase 4 completion summary comparing:
    - DB state before Phase 4 vs after
    - lesson_vocabulary: 5017 (all is_new=TRUE) → N (split new/review)
    - lessons: 747 → ~1073
    - vocabulary_pool: 0 → N
    - New tables created: 5
  - Document any known limitations:
    - C2 vocabulary pool is thin (~39 GL words + cross-level supplement)
    - reading_content is schema-only (no content)
    - Lesson content for Practice/Task/Assessment/Project types is metadata-only

  **Must NOT do**:
  - DO NOT modify any data

  **Recommended Agent Profile**:
  - **Category**: `quick`
    - Reason: Running scripts and generating summary — trivial
  - **Skills**: [`efa-db`]
    - `efa-db`: Database read operations

  **Parallelization**:
  - **Can Run In Parallel**: YES (with Task 13)
  - **Parallel Group**: Wave 5 (final)
  - **Blocks**: None
  - **Blocked By**: ALL previous tasks

  **References**: Same as Task 13

  **Acceptance Criteria**:

  **Agent-Executed QA Scenarios:**

  ```
  Scenario: Phase 4 completion report generated
    Tool: Bash (Python + psql)
    Steps:
      1. Run full test suite and verify.py
      2. Generate before/after comparison
      3. Document known limitations
    Expected Result: Clear completion report with all metrics
    Evidence: Console output captured
  ```

  **Commit**: NO (reporting only)

---

## Commit Strategy

| After Task | Message | Files | Verification |
|------------|---------|-------|--------------|
| 1 | `feat(schema): add Phase 4 tables + fix UUID bug + backup` | `sql/009_phase4_schema.sql` | psql table checks |
| 2 | `feat(vocab): add constraint-based vocabulary redistribution algorithm` | `src/vocabulary/`, `tests/test_vocabulary/` | `pytest tests/test_vocabulary/` |
| 3 | `feat(course): create English course entity and link modules` | SQL script | psql checks |
| 4 | `refactor(verify): update checks for Phase 4 lesson types` | `src/population/verify.py` | `pytest tests/` |
| 5 | `feat(vocab): add DB integration for vocab redistribution` | `src/population/vocab_rebuild.py` | `--dry-run` |
| 6 | `feat(vocab): populate vocabulary_pool with unused GSE vocabulary` | script | psql pool counts |
| 7 | `feat(vocab): execute lesson_vocabulary complete rebuild` | N/A (DB op) | psql distribution |
| 8 | `fix(summaries): update key_vocabulary for redistributed vocab` | script | psql spot check |
| 9 | `feat(lessons): add Practice/Task/Assessment/Project lessons` | `src/population/enhanced_lessons.py` | psql type counts |
| 10 | `feat(summaries): generate summaries for new lesson types` | script | psql 1:1 check |
| 11 | `feat(schema): add indexes to reading_content` | SQL | psql index check |
| 12 | `feat(paths): create 2 learner paths with variants` | `src/population/learner_paths.py` | psql path checks |

---

## Success Criteria

### Verification Commands
```bash
# Full verify.py
python -m src.population.verify
# Expected: exit code 0, all checks PASS

# Full test suite
python -m pytest tests/ -v
# Expected: exit code 0, >220 tests pass

# Key DB metrics
docker run --rm -e PGPASSWORD='12345678zWD..' postgres:16-alpine psql -h 111.229.142.51 -U myuser -d efa_dev_db -c "
SELECT 'lessons' as tbl, COUNT(*) as cnt FROM lessons
UNION ALL SELECT 'lesson_vocabulary', COUNT(*) FROM lesson_vocabulary
UNION ALL SELECT 'lesson_summaries', COUNT(*) FROM lesson_summaries
UNION ALL SELECT 'vocabulary_pool', COUNT(*) FROM vocabulary_pool
UNION ALL SELECT 'english_courses', COUNT(*) FROM english_courses
UNION ALL SELECT 'curriculum_paths', COUNT(*) FROM curriculum_paths
UNION ALL SELECT 'path_nodes', COUNT(*) FROM path_nodes
UNION ALL SELECT 'lesson_variants', COUNT(*) FROM lesson_variants
UNION ALL SELECT 'reading_content', COUNT(*) FROM reading_content
UNION ALL SELECT 'lesson_vocabulary_backup_phase3', COUNT(*) FROM lesson_vocabulary_backup_phase3
ORDER BY tbl;
"
# Expected: lessons>1000, lesson_vocabulary>3500, vocabulary_pool>25000,
# english_courses=1, curriculum_paths=2, path_nodes>200, lesson_variants>200,
# reading_content=0, lesson_vocabulary_backup_phase3=5017
```

### Final Checklist
- [x] All "Must Have" present (backup, dry-run modes, C2 handling, review-from-earlier)
- [x] All "Must NOT Have" absent (no grammar changes, no reading content, no spaced-rep logic)
- [x] All tests pass (`pytest` + `verify.py`)
- [x] Backup table exists and has correct count
- [x] lesson_vocabulary has proper new/review split
- [x] vocabulary_pool populated for all levels
- [x] 2 learner paths with full node coverage
- [x] ~326 new lesson rows with summaries
- [x] english_courses linked to all 48 modules
- [x] user_vocabulary_mastery UUID bug fixed
