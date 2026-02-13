# EFA English Course Restructure & Lesson Summary Generation (Phase 1 MVP)

## TL;DR

> **Quick Summary**: Restructure the EFA English course from a purely grammar-driven organization to a topic/scenario-driven module system while preserving the perfect CEFR grammar alignment. Phase 1 delivers: modules table, GSE objective linking, descriptive titles, and bilingual lesson summaries.
> 
> **Deliverables**:
> - New `modules` table with 8-12 life themes per CEFR level
> - New `lesson_summaries` table with bilingual (EN+CN) structured content for all 747 lessons
> - Units mapped to modules via `module_id` column
> - GSE Learning Objectives linked to units and lessons
> - Descriptive lesson titles replacing generic "GRAMMAR — Lesson N"
> - All changes applied to `efa_dev_db`
> 
> **Estimated Effort**: Large
> **Parallel Execution**: YES - 3 waves
> **Critical Path**: Task 1 (Module Design) → Task 3 (Unit Mapping) → Task 5 (GSE Linking) → Task 7 (Summary Generation)

---

## Context

### Original Request
Review the already-arranged English course in efa_dev_db (built on CEFR/EGP/EVP/GSE standards), optimize from a holistic perspective, then generate content summaries for each lesson into a separate table.

### Interview Summary
**Key Discussions**:
- User chose FULL restructure with new module/theme layer (not just summaries)
- MVP-first approach: Phase 1 covers structure + summaries, Phase 2 covers vocab redistribution
- Lesson summaries go in a NEW `lesson_summaries` table (not in lessons.description)
- Bilingual format: Can-Do(EN) + Chinese explanation + Grammar + Vocabulary + Output description
- Vocab per lesson to be reduced from 7→3-5 new + 2-3 review (Phase 2)

**Research Findings**:
- Oracle: Communicative/task-based + form-focused instruction in context outperforms decontextualized grammar sequencing
- Oracle: Chinese learners want explicit grammar rules BUT attached to use-in-context
- Oracle: Each lesson should map to 1 primary GSE can-do + 1 scenario + 1 grammar focus + controlled vocab
- Oracle: Avoid pure semantic clustering in vocab (causes interference); use spaced recycling
- Metis: Module count should be 8-12 per level (not 12-18) because lower levels have only 12-14 units
- Metis: The 3 existing "courses" are programming courses (Go, Flutter, go-zero) — unrelated to English units
- Metis: MIXED grammar category (6 units) needs special handling — no natural thematic home
- Metis: Numbered duplicates (MODALITY 1-4) should map to the same module

### Metis Review
**Identified Gaps** (addressed):
- Module count per level adjusted to 8-12 (variable based on unit count)
- MIXED category handling defined — assign to most thematically relevant module based on sub_category
- Numbered grammar units (MODALITY 1-4) map to same module
- Review lessons get distinct summary treatment
- GSE-to-lesson linking requires intelligent matching (not simple FK)
- No course entity for English — need to create one or note as Phase 2
- Existing topics table (67 entries) informs but doesn't constrain module design

---

## Work Objectives

### Core Objective
Transform the course presentation from grammar-centric to topic/scenario-driven by adding a modules layer, linking GSE learning objectives, and generating bilingual lesson summaries — while preserving the existing CEFR grammar backbone.

### Concrete Deliverables
1. `modules` table: ~60-72 rows (8-12 per CEFR level × 6 levels)
2. `units.module_id` column: all 115 units mapped to a module
3. `units.gse_learning_objective_id` + `lessons.gse_learning_objective_id`: populated from GSE data
4. `lessons.title`: updated from "GRAMMAR — Lesson N" to descriptive titles
5. `lesson_summaries` table: 747 rows with bilingual structured content

### Definition of Done
- [x] `SELECT COUNT(*) FROM modules` returns 60-72 rows
- [x] `SELECT COUNT(*) FROM units WHERE module_id IS NULL` returns 0
- [x] `SELECT COUNT(*) FROM lessons WHERE title ~ '— Lesson [0-9]+$'` returns 0 (no generic titles)
- [x] `SELECT COUNT(*) FROM lesson_summaries` returns 747
- [x] `SELECT COUNT(*) FROM lesson_summaries WHERE can_do_en IS NULL OR can_do_cn IS NULL` returns 0
- [x] All existing unit/lesson/grammar/vocab row counts unchanged (115/747/5017/1298)
- [x] Grammar CEFR alignment preserved: `SELECT DISTINCT cl.code, eg.cefr_level FROM lessons l JOIN units u ON l.unit_id = u.id JOIN cefr_levels cl ON u.cefr_level_id = cl.id JOIN lesson_grammar lg ON lg.lesson_id = l.id JOIN egp_grammar_items eg ON lg.egp_grammar_item_id = eg.id WHERE cl.code != eg.cefr_level` returns 0 rows

### Must Have
- Module names are life-relevant themes (Travel, Work, Health, Daily Life, etc.) — not grammar categories
- Each module contains 1-4 related grammar units
- Lesson summaries include BOTH English and Chinese content
- GSE learning objectives are linked at both unit and lesson level
- Lesson titles are descriptive and unique within their unit

### Must NOT Have (Guardrails)
- **DO NOT** change lesson_grammar or lesson_vocabulary data (Phase 2)
- **DO NOT** modify existing primary keys, column types, or foreign keys
- **DO NOT** delete or rename existing tables
- **DO NOT** change unit/lesson counts (must remain 115/747)
- **DO NOT** rearrange grammar item assignments to different lessons
- **DO NOT** create UI or API endpoints — database changes only
- **DO NOT** populate vocabulary_pool (Phase 2)
- **DO NOT** change lesson_type ratios (632 learning + 115 review)
- **DO NOT** use the `courses` table (it contains unrelated Go/Flutter/go-zero courses)

---

## Verification Strategy (MANDATORY)

> **UNIVERSAL RULE: ZERO HUMAN INTERVENTION**
> ALL verification is executed by the agent using SQL queries against the database.

### Test Decision
- **Infrastructure exists**: YES — PostgreSQL DB accessible via Docker
- **Automated tests**: Tests-after — verification SQL queries after each task
- **Framework**: Docker + psql (same pattern used for all DB access)

### Agent-Executed QA: DB Connection Template
```bash
docker run --rm -e PGPASSWORD='12345678zWD..' postgres:16-alpine \
  psql -h 111.229.142.51 -U myuser -d efa_dev_db -c "<SQL>"
```

**IMPORTANT**: The ReadOnly user (`ReadOnlyAdminEfa0201`) currently fails authentication. Use `myuser` for ALL operations but ALWAYS ask user approval before any write operations (INSERT/UPDATE/DELETE/ALTER/CREATE).

---

## Execution Strategy

### Parallel Execution Waves

```
Wave 1 (Start Immediately):
├── Task 1: Design modules taxonomy (no DB writes, pure analysis)
└── Task 2: Create lesson_summaries table schema (DDL only)

Wave 2 (After Wave 1):
├── Task 3: Create modules table + map units → modules (depends: Task 1)
├── Task 4: Generate descriptive lesson titles (independent of Task 3)
└── Task 5: Link GSE learning objectives to units/lessons (can start after Task 1 for context)

Wave 3 (After Wave 2):
└── Task 6: Generate and populate lesson summaries (depends: Tasks 3, 4, 5)

Post-Wave: 
└── Task 7: Final integrity verification (depends: all above)
```

### Dependency Matrix

| Task | Depends On | Blocks | Can Parallelize With |
|------|------------|--------|---------------------|
| 1 | None | 3, 5, 6 | 2 |
| 2 | None | 6 | 1 |
| 3 | 1 | 6 | 4, 5 |
| 4 | None | 6 | 3, 5 |
| 5 | 1 | 6 | 3, 4 |
| 6 | 2, 3, 4, 5 | 7 | None |
| 7 | 6 | None | None (final) |

### Agent Dispatch Summary

| Wave | Tasks | Recommended Agents |
|------|-------|-------------------|
| 1 | 1, 2 | task(category="ultrabrain") + task(category="quick") in parallel |
| 2 | 3, 4, 5 | 3 parallel tasks, each task(category="unspecified-high") |
| 3 | 6 | task(category="ultrabrain") — complex generation logic |
| Post | 7 | task(category="quick") — verification only |

---

## TODOs

- [x] 1. Design Modules Taxonomy — Define 8-12 Life Themes per CEFR Level

  **What to do**:
  - Analyze the 115 units and their grammar categories to identify natural thematic groupings
  - For each CEFR level, design 8-12 modules based on life themes that can naturally host the grammar points at that level
  - Each module should have: name (EN), name (CN), description, target CEFR level, sort_order
  - Map grammar super-categories to themes. E.g.:
    - FUTURE + PRESENT → "Plans & Routines" / "计划与日常"
    - MODALITY (1-4) → "Expressing Ability & Possibility" / "表达能力与可能性"
    - NOUNS + DETERMINERS → "Describing Your World" / "描述你的世界"
    - MIXED → assign based on sub_category content
  - Produce a complete mapping document: `{module_name → [unit_ids]}` for all 115 units
  - Consider pedagogical progression: simpler themes earlier, complex themes later within each level
  - Cross-reference with the 67 existing `topics` table entries for naming inspiration
  - Ensure no unit is left unmapped

  **Thematic Design Guidelines (from Oracle)**:
  - Recommended themes per CEFR band: Daily routines, Food, Shopping, Travel, Work, Study, Health, Online life, Services, Socializing, Opinions, News/media
  - A1 themes should be concrete and personal (Me, My Family, My Home)
  - C2 themes should be abstract and societal (Ethics, Innovation, Cultural Critique)
  - Each module should naturally require 2-4 grammar categories to enable communication in that scenario

  **Must NOT do**:
  - Don't create modules with only 1 unit (minimum 2 units per module)
  - Don't split numbered grammar variants (MODALITY 1-4 should all go to same module)
  - Don't ignore the MIXED category — always assign it somewhere logical
  - Don't make theme names too academic — they should feel approachable to Chinese learners

  **Recommended Agent Profile**:
  - **Category**: `ultrabrain`
    - Reason: Requires deep pedagogical reasoning + data analysis + creative taxonomy design
  - **Skills**: [`efa-db`]
    - `efa-db`: Need to query current unit/grammar structure for informed module design

  **Parallelization**:
  - **Can Run In Parallel**: YES
  - **Parallel Group**: Wave 1 (with Task 2)
  - **Blocks**: Tasks 3, 5, 6
  - **Blocked By**: None

  **References**:

  **Pattern References**:
  - `units` table: `SELECT id, cefr_level_id, title, grammar_super_category, grammar_sub_category FROM units ORDER BY cefr_level_id, sort_order` — All 115 units with their grammar categories
  - `topics` table: `SELECT id, name FROM topics ORDER BY sort_order` — 67 existing topic names for inspiration
  - `cefr_levels` table: GSE ranges per level — A1(22-29), A2(30-42), B1(43-58), B2(59-75), C1(76-84), C2(85-90)

  **Data Context** (unit counts per CEFR level):
  - A1: 12 units (ADJECTIVES, ADVERBS, CLAUSES, CONJUNCTIONS, DETERMINERS, MIXED, MODALITY, NEGATION, NOUNS, PRESENT, PRONOUNS, VERBS)
  - A2: 22 units (adds FUTURE, PASSIVES, PAST, PREPOSITIONS, QUESTIONS + numbered variants)
  - B1: 27 units (adds DISCOURSE MARKERS, REPORTED SPEECH, CLAUSES 3, MODALITY 4)
  - B2: 22 units (similar spread to A2 but higher-level grammar)
  - C1: 18 units (adds FOCUS)
  - C2: 14 units (most compact)

  **External References**:
  - CEFR Companion Volume: Topic areas for language use (personal, public, occupational, educational domains)
  - GSE Teacher Toolkit topic taxonomy: 67 topics already in DB

  **Acceptance Criteria**:

  - [ ] Complete taxonomy document produced as a markdown file OR structured SQL output
  - [ ] Every CEFR level has 8-12 modules defined
  - [ ] All 115 units are mapped to a module (no orphans)
  - [ ] No module has fewer than 2 units
  - [ ] MIXED category units are assigned (not left as "misc")
  - [ ] Numbered variants (MODALITY 1-4) go to the same module
  - [ ] Each module has both EN and CN names

  **Agent-Executed QA Scenarios:**

  ```
  Scenario: Verify taxonomy completeness
    Tool: Bash (psql)
    Steps:
      1. Query: SELECT COUNT(DISTINCT unit_id) from the mapping output
      2. Assert: count = 115
      3. Query: Verify no module has < 2 units
      4. Assert: MIN(units_per_module) >= 2
    Expected Result: All units mapped, no thin modules
    Evidence: Query output saved
  ```

  **Commit**: YES
  - Message: `feat(course): design module taxonomy for 6 CEFR levels`
  - Files: Taxonomy document/output
  - Pre-commit: Verify document completeness

---

- [x] 2. Create Database Schema — lesson_summaries Table + modules Table DDL

  **What to do**:
  - Design and execute DDL to create `modules` table:
    ```sql
    CREATE TABLE modules (
      id SERIAL PRIMARY KEY,
      cefr_level_id INTEGER NOT NULL REFERENCES cefr_levels(id),
      name_en VARCHAR NOT NULL,
      name_cn VARCHAR NOT NULL,
      description_en TEXT,
      description_cn TEXT,
      sort_order INTEGER NOT NULL,
      created_at TIMESTAMPTZ DEFAULT NOW()
    );
    ```
  - Add `module_id` column to `units` table:
    ```sql
    ALTER TABLE units ADD COLUMN module_id INTEGER REFERENCES modules(id);
    ```
  - Design and execute DDL to create `lesson_summaries` table:
    ```sql
    CREATE TABLE lesson_summaries (
      id SERIAL PRIMARY KEY,
      lesson_id INTEGER NOT NULL UNIQUE REFERENCES lessons(id),
      can_do_en TEXT NOT NULL,           -- "I can describe my daily routine using present simple."
      can_do_cn TEXT NOT NULL,           -- "我能够使用一般现在时描述我的日常生活。"
      grammar_focus_en TEXT NOT NULL,    -- "Present Simple: affirmative, negative, questions"
      grammar_focus_cn TEXT NOT NULL,    -- "一般现在时：肯定句、否定句、疑问句"
      key_vocabulary TEXT,               -- Comma-separated or JSON list of key words
      scenario_en TEXT,                  -- "Telling a new friend about your typical day"
      scenario_cn TEXT,                  -- "向新朋友介绍你的一天"
      expected_output_en TEXT,           -- "Produce 3-4 sentences about your morning routine"
      expected_output_cn TEXT,           -- "说出3-4句关于你早晨日常的句子"
      lesson_type VARCHAR NOT NULL,      -- 'learning' or 'review'
      created_at TIMESTAMPTZ DEFAULT NOW(),
      updated_at TIMESTAMPTZ DEFAULT NOW()
    );
    ```
  - Add `gse_learning_objective_id` column to `lessons` table (if not exists):
    ```sql
    ALTER TABLE lessons ADD COLUMN gse_learning_objective_id UUID REFERENCES gse_learning_objectives(id);
    ```
  - Verify all DDL executed successfully

  **Must NOT do**:
  - Don't modify existing column types or constraints
  - Don't add NOT NULL constraints to existing columns
  - Don't drop any existing indexes

  **Recommended Agent Profile**:
  - **Category**: `quick`
    - Reason: Straightforward DDL execution — schema is already designed above
  - **Skills**: [`efa-db`]
    - `efa-db`: Database connection details and safety protocols

  **Parallelization**:
  - **Can Run In Parallel**: YES
  - **Parallel Group**: Wave 1 (with Task 1)
  - **Blocks**: Task 6
  - **Blocked By**: None

  **References**:

  **Schema References**:
  - `cefr_levels` table: `id` column (INTEGER, PK) — referenced by modules
  - `lessons` table: `id` column (INTEGER, PK) — referenced by lesson_summaries
  - `gse_learning_objectives` table: `id` column (UUID, PK) — referenced by new lessons column
  - Existing FK pattern: `units_cefr_level_id_fkey` — follow same naming convention

  **Acceptance Criteria**:

  - [ ] `SELECT COUNT(*) FROM information_schema.tables WHERE table_name = 'modules'` returns 1
  - [ ] `SELECT COUNT(*) FROM information_schema.tables WHERE table_name = 'lesson_summaries'` returns 1
  - [ ] `SELECT column_name FROM information_schema.columns WHERE table_name = 'units' AND column_name = 'module_id'` returns 1 row
  - [ ] `SELECT column_name FROM information_schema.columns WHERE table_name = 'lessons' AND column_name = 'gse_learning_objective_id'` returns 1 row
  - [ ] Existing data unaffected: `SELECT COUNT(*) FROM units` still returns 115, `SELECT COUNT(*) FROM lessons` still returns 747

  **Agent-Executed QA Scenarios:**

  ```
  Scenario: Verify all schema changes applied correctly
    Tool: Bash (psql via Docker)
    Steps:
      1. Run: SELECT table_name FROM information_schema.tables WHERE table_name IN ('modules', 'lesson_summaries') ORDER BY table_name
      2. Assert: Both tables exist
      3. Run: SELECT column_name, data_type FROM information_schema.columns WHERE table_name = 'modules' ORDER BY ordinal_position
      4. Assert: All expected columns present with correct types
      5. Run: SELECT column_name, data_type FROM information_schema.columns WHERE table_name = 'lesson_summaries' ORDER BY ordinal_position
      6. Assert: All expected columns present with correct types
      7. Run: SELECT COUNT(*) FROM units; SELECT COUNT(*) FROM lessons
      8. Assert: 115 and 747 respectively (unchanged)
    Expected Result: Schema correctly extended, existing data intact
    Evidence: Query outputs captured

  Scenario: Verify foreign key constraints
    Tool: Bash (psql via Docker)
    Steps:
      1. Run: INSERT INTO modules (cefr_level_id, name_en, name_cn, sort_order) VALUES (999, 'test', 'test', 1)
      2. Assert: FK violation error (cefr_level_id 999 doesn't exist)
      3. Run: INSERT INTO lesson_summaries (lesson_id, can_do_en, can_do_cn, grammar_focus_en, grammar_focus_cn, lesson_type) VALUES (99999, 'test', 'test', 'test', 'test', 'learning')
      4. Assert: FK violation error (lesson_id 99999 doesn't exist)
    Expected Result: FK constraints properly enforced
    Evidence: Error messages captured
  ```

  **Commit**: YES
  - Message: `feat(schema): create modules and lesson_summaries tables, extend units and lessons`
  - Files: DDL statements
  - Pre-commit: Verify tables exist and constraints work

---

- [x] 3. Populate Modules Table and Map Units to Modules

  **What to do**:
  - Using the taxonomy from Task 1, INSERT all module rows into the `modules` table
  - UPDATE each unit's `module_id` to point to its assigned module
  - Verify the mapping is complete and correct
  - Example INSERT pattern:
    ```sql
    INSERT INTO modules (cefr_level_id, name_en, name_cn, description_en, description_cn, sort_order)
    VALUES
      (1, 'Me & My World', '我和我的世界', 'Talk about yourself, your family, and your immediate surroundings', '谈论自己、家人和你身边的环境', 1),
      ...
    ```
  - Example UPDATE pattern:
    ```sql
    UPDATE units SET module_id = (SELECT id FROM modules WHERE name_en = 'Me & My World' AND cefr_level_id = 1)
    WHERE id IN (415, 417, 418);  -- NOUNS, PRONOUNS, VERBS
    ```

  **Must NOT do**:
  - Don't leave any unit with NULL module_id
  - Don't assign units to modules of a different CEFR level
  - Don't modify any other unit columns

  **Recommended Agent Profile**:
  - **Category**: `unspecified-high`
    - Reason: Data population requires careful SQL generation based on Task 1's taxonomy
  - **Skills**: [`efa-db`]
    - `efa-db`: Database connection for INSERT/UPDATE operations

  **Parallelization**:
  - **Can Run In Parallel**: YES
  - **Parallel Group**: Wave 2 (with Tasks 4, 5)
  - **Blocks**: Task 6
  - **Blocked By**: Task 1 (needs taxonomy), Task 2 (needs modules table)

  **References**:

  **Dependencies**:
  - Task 1 output: Complete taxonomy mapping `{module → [unit_ids]}`
  - Task 2 output: `modules` table created, `units.module_id` column added

  **Data References**:
  - `units` table: `SELECT id, cefr_level_id, title, grammar_super_category FROM units ORDER BY cefr_level_id, sort_order` — All 115 units to map
  - `cefr_levels` table: `SELECT id, code FROM cefr_levels` — FK values for module creation

  **Acceptance Criteria**:

  - [ ] `SELECT COUNT(*) FROM modules` returns expected count (60-72)
  - [ ] `SELECT COUNT(*) FROM units WHERE module_id IS NULL` returns 0
  - [ ] `SELECT u.cefr_level_id = m.cefr_level_id AS matched FROM units u JOIN modules m ON u.module_id = m.id WHERE u.cefr_level_id != m.cefr_level_id` returns 0 rows (no cross-level mapping)
  - [ ] `SELECT m.id, m.name_en, COUNT(u.id) FROM modules m LEFT JOIN units u ON u.module_id = m.id GROUP BY m.id, m.name_en HAVING COUNT(u.id) < 2` returns 0 rows (no thin modules)
  - [ ] `SELECT COUNT(*) FROM units` still returns 115

  **Agent-Executed QA Scenarios:**

  ```
  Scenario: Verify module population and unit mapping
    Tool: Bash (psql via Docker)
    Steps:
      1. Run: SELECT cl.code, m.name_en, m.name_cn, COUNT(u.id) as unit_count FROM modules m JOIN cefr_levels cl ON m.cefr_level_id = cl.id LEFT JOIN units u ON u.module_id = m.id GROUP BY cl.code, cl.sort_order, m.name_en, m.name_cn, m.sort_order ORDER BY cl.sort_order, m.sort_order
      2. Assert: Every module has >= 2 units
      3. Assert: Every CEFR level has 8-12 modules
      4. Run: SELECT COUNT(*) FROM units WHERE module_id IS NULL
      5. Assert: 0 (no orphan units)
    Expected Result: Complete, balanced module assignment
    Evidence: Full mapping table output

  Scenario: Verify CEFR level consistency
    Tool: Bash (psql via Docker)
    Steps:
      1. Run: SELECT u.id, u.title, u.cefr_level_id as unit_cefr, m.cefr_level_id as module_cefr FROM units u JOIN modules m ON u.module_id = m.id WHERE u.cefr_level_id != m.cefr_level_id
      2. Assert: 0 rows returned (no cross-level errors)
    Expected Result: Units only assigned to same-level modules
    Evidence: Query output
  ```

  **Commit**: YES (groups with Task 2)
  - Message: `feat(course): populate modules and map all 115 units`
  - Files: SQL insert/update statements
  - Pre-commit: Run acceptance criteria queries

---

- [x] 4. Generate Descriptive Lesson Titles

  **What to do**:
  - Replace all 747 generic "GRAMMAR — Lesson N" titles with descriptive ones
  - Title generation logic should use:
    - The lesson's grammar items (EGP can_do_statement + guideword)
    - The lesson type (learning vs review)
    - The lesson's sort_order within its unit
  - Title format guidelines:
    - Learning lessons: Focus on the grammar capability, e.g. "Using 'will' for Predictions" or "Past Simple: Negative Forms"
    - Review lessons: "Review: [Unit Grammar Category] — Key Patterns"
    - Max 60 characters
    - English only (Chinese versions will be in lesson_summaries)
  - Strategy: Use a SQL query to build titles from EGP data:
    ```sql
    -- For each lesson, get its primary grammar guideword
    SELECT l.id, l.title, 
           eg.guideword, eg.sub_category,
           l.lesson_type
    FROM lessons l
    JOIN lesson_grammar lg ON lg.lesson_id = l.id AND lg.sort_order = 1
    JOIN egp_grammar_items eg ON lg.egp_grammar_item_id = eg.id
    ORDER BY l.unit_id, l.sort_order;
    ```
  - The primary grammar item (sort_order=1 in lesson_grammar) should drive the title
  - Clean up guidewords: Remove "FORM:", "USE:" prefixes, capitalize appropriately

  **Must NOT do**:
  - Don't change any other lesson columns (unit_id, sort_order, topic_id, lesson_type, etc.)
  - Don't create duplicate titles within the same unit
  - Don't make titles too long (>60 chars) or too vague

  **Recommended Agent Profile**:
  - **Category**: `unspecified-high`
    - Reason: Requires querying 747 lessons, parsing EGP guidewords, generating clean titles
  - **Skills**: [`efa-db`]
    - `efa-db`: Database connection for SELECT + UPDATE

  **Parallelization**:
  - **Can Run In Parallel**: YES
  - **Parallel Group**: Wave 2 (with Tasks 3, 5)
  - **Blocks**: Task 6
  - **Blocked By**: None (uses existing data only)

  **References**:

  **Data References**:
  - `lesson_grammar` table: `lg.lesson_id`, `lg.sort_order`, `lg.egp_grammar_item_id` — links lessons to grammar items
  - `egp_grammar_items` table: `eg.guideword`, `eg.sub_category`, `eg.can_do_statement` — source for title text
  - Current lesson titles: All follow "GRAMMAR — Lesson N" pattern (747/747 confirmed)

  **Example Data** (B1 FUTURE unit):
  - Lesson 1, grammar guideword: "USE: FUTURE ARRANGEMENTS" → Title: "Future Arrangements with Present Continuous"
  - Lesson 2, grammar guideword: "USE:IMMEDIATE PLANS WITH 'SHALL'" → Title: "Making Plans with 'Shall'"
  - Lesson 7 (review), grammar guideword: "FORM: WITH ADVERBS" → Title: "Review: Future Tenses — Key Patterns"

  **Acceptance Criteria**:

  - [ ] `SELECT COUNT(*) FROM lessons WHERE title ~ '— Lesson [0-9]+$'` returns 0 (no generic titles remain)
  - [ ] `SELECT COUNT(*) FROM lessons` still returns 747
  - [ ] `SELECT MAX(LENGTH(title)) FROM lessons` returns <= 80
  - [ ] `SELECT unit_id, title, COUNT(*) FROM lessons GROUP BY unit_id, title HAVING COUNT(*) > 1` returns 0 rows (no duplicates within units)
  - [ ] Review lessons all contain "Review" in title: `SELECT COUNT(*) FROM lessons WHERE lesson_type = 'review' AND title NOT LIKE '%Review%'` returns 0

  **Agent-Executed QA Scenarios:**

  ```
  Scenario: Verify title quality for sample lessons
    Tool: Bash (psql via Docker)
    Steps:
      1. Run: SELECT l.title, l.lesson_type FROM lessons l JOIN units u ON l.unit_id = u.id WHERE u.cefr_level_id = 1 ORDER BY u.sort_order, l.sort_order LIMIT 20
      2. Assert: No "— Lesson N" patterns
      3. Assert: Titles are descriptive and related to grammar content
      4. Run: Same query for B1 and C1 levels
      5. Assert: Appropriate complexity progression in title language
    Expected Result: Meaningful, unique, grammar-relevant titles
    Evidence: Sample title listings for A1, B1, C1

  Scenario: Verify no data corruption
    Tool: Bash (psql via Docker)
    Steps:
      1. Run: SELECT COUNT(*) FROM lessons
      2. Assert: 747
      3. Run: SELECT COUNT(DISTINCT unit_id) FROM lessons
      4. Assert: 115
      5. Run: SELECT lesson_type, COUNT(*) FROM lessons GROUP BY lesson_type
      6. Assert: learning=632, review=115
    Expected Result: Only title column changed, all else intact
    Evidence: Count verification output
  ```

  **Commit**: YES
  - Message: `feat(course): replace generic lesson titles with descriptive grammar-based titles`
  - Files: SQL update statements
  - Pre-commit: Run title quality checks

---

- [x] 5. Link GSE Learning Objectives to Units and Lessons

  **What to do**:
  - For each unit, find the most relevant GSE Learning Objective and set `units.gse_learning_objective_id`
  - For each lesson, find the most relevant GSE Learning Objective and set `lessons.gse_learning_objective_id`
  - Matching strategy:
    1. Match by CEFR level (must be same level)
    2. Match by skill type — determine primary skill from lesson context:
       - Grammar-focused lessons → Speaking (most grammar practice is oral)
       - Lessons with DISCOURSE MARKERS / REPORTED SPEECH → Writing or Speaking
    3. Match by semantic similarity between EGP can_do_statement and GSE descriptor
  - For units: The GSE objective should represent the overarching capability the unit enables
  - For lessons: The GSE objective should represent the specific micro-skill the lesson teaches
  - Available GSE Learning Objectives:
    ```
    <A1: L(125) R(96) S(189) W(97)
    A1: L(174) R(119) S(277) W(119)
    A2/A2+: L(288) R(291) S(756) W(428)
    B1/B1+: L(263) R(283) S(723) W(549)
    B2/B2+: L(258) R(251) S(780) W(537)
    C1: L(83) R(75) S(243) W(190)
    C2: L(37) R(44) S(106) W(111)
    ```
  - Approach: Use text matching between grammar can-do statements and GSE descriptors. This may require a fuzzy matching script or LLM-assisted matching.

  **Must NOT do**:
  - Don't assign GSE objectives from wrong CEFR level
  - Don't modify `gse_learning_objectives` table data
  - Don't assign the same GSE objective to all lessons in a unit (each should be unique if possible)

  **Recommended Agent Profile**:
  - **Category**: `ultrabrain`
    - Reason: Requires intelligent semantic matching between EGP grammar can-do statements and GSE learning objectives — non-trivial NLP task
  - **Skills**: [`efa-db`]
    - `efa-db`: Database connection for queries and updates

  **Parallelization**:
  - **Can Run In Parallel**: YES
  - **Parallel Group**: Wave 2 (with Tasks 3, 4)
  - **Blocks**: Task 6
  - **Blocked By**: Task 1 (module context helps prioritize skills), Task 2 (column must exist)

  **References**:

  **Data References**:
  - `gse_learning_objectives` table: `SELECT id, descriptor, gse_level, cefr_level, skill FROM gse_learning_objectives WHERE cefr_level = 'A1' ORDER BY gse_level, skill` — Target objectives to match
  - `egp_grammar_items` table: `eg.can_do_statement` — Source statements to match FROM
  - `lesson_grammar` with `egp_grammar_items` join: The grammar content per lesson

  **Example Matching** (A1 level):
  - EGP: "Can use the irregular superlative adjective 'best' in the phrase 'my best friend'."
  - → GSE: "Can answer simple questions about objects (e.g. colour, size)." [Speaking, A1, GSE 22]
  - Better match → GSE: "Can describe familiar people in a basic way." [Speaking, A1, GSE 24]

  **Acceptance Criteria**:

  - [ ] `SELECT COUNT(*) FROM units WHERE gse_learning_objective_id IS NULL` returns 0
  - [ ] `SELECT COUNT(*) FROM lessons WHERE lesson_type = 'learning' AND gse_learning_objective_id IS NULL` returns 0
  - [ ] Review lessons: GSE linking is optional (may be NULL for review type)
  - [ ] No cross-level assignments: `SELECT l.id FROM lessons l JOIN units u ON l.unit_id = u.id JOIN cefr_levels cl ON u.cefr_level_id = cl.id JOIN gse_learning_objectives glo ON l.gse_learning_objective_id = glo.id WHERE cl.code != glo.cefr_level AND NOT (cl.code = 'A1' AND glo.cefr_level = '<A1')` returns 0 rows
  - [ ] `SELECT COUNT(*) FROM gse_learning_objectives` unchanged (no new rows added)

  **Agent-Executed QA Scenarios:**

  ```
  Scenario: Verify GSE linking quality for A1 lessons
    Tool: Bash (psql via Docker)
    Steps:
      1. Run: SELECT l.title, glo.descriptor, glo.skill, glo.cefr_level FROM lessons l JOIN gse_learning_objectives glo ON l.gse_learning_objective_id = glo.id JOIN units u ON l.unit_id = u.id WHERE u.cefr_level_id = 1 ORDER BY u.sort_order, l.sort_order LIMIT 20
      2. Assert: All GSE descriptors are A1 level
      3. Assert: Descriptors are semantically relevant to the lesson's grammar focus
      4. Run: Same check for B2 and C1
    Expected Result: Meaningful GSE-to-lesson alignment
    Evidence: Sample listings for A1, B2, C1

  Scenario: Verify no cross-level contamination
    Tool: Bash (psql via Docker)
    Steps:
      1. Run: SELECT l.id, cl.code as lesson_cefr, glo.cefr_level as gse_cefr FROM lessons l JOIN units u ON l.unit_id = u.id JOIN cefr_levels cl ON u.cefr_level_id = cl.id JOIN gse_learning_objectives glo ON l.gse_learning_objective_id = glo.id WHERE cl.code != glo.cefr_level AND NOT (cl.code = 'A1' AND glo.cefr_level IN ('<A1', 'A1'))
      2. Assert: 0 rows
    Expected Result: All GSE objectives at correct CEFR level
    Evidence: Query output
  ```

  **Commit**: YES
  - Message: `feat(course): link GSE learning objectives to all units and lessons`
  - Files: SQL update statements / matching script
  - Pre-commit: Run cross-level check

---

- [x] 6. Generate and Populate Bilingual Lesson Summaries

  **What to do**:
  - For all 747 lessons, generate structured bilingual summaries and INSERT into `lesson_summaries`
  - Data sources for each summary:
    1. **Grammar focus**: From `lesson_grammar` → `egp_grammar_items` (can_do_statement, guideword, sub_category)
    2. **Vocabulary**: From `lesson_vocabulary` → `gse_vocabulary` (word, definition, topic)
    3. **GSE Objective**: From `lessons.gse_learning_objective_id` → `gse_learning_objectives` (descriptor, skill)
    4. **Module context**: From `units.module_id` → `modules` (name_en, name_cn) — the thematic frame
    5. **Lesson type**: learning vs review (different summary templates)
  
  - **Summary Template for Learning Lessons**:
    ```
    can_do_en: "I can [GSE descriptor adapted to first person]"
    can_do_cn: "[对应中文翻译]"
    grammar_focus_en: "[EGP sub_category]: [cleaned guideword summary]"
    grammar_focus_cn: "[语法焦点中文版]"
    key_vocabulary: "word1, word2, word3, ..." (from lesson_vocabulary)
    scenario_en: "Imagine you are [scenario derived from module theme + grammar context]"
    scenario_cn: "[场景中文版]"
    expected_output_en: "You will be able to [specific production task]"
    expected_output_cn: "[预期产出中文版]"
    lesson_type: "learning"
    ```

  - **Summary Template for Review Lessons**:
    ```
    can_do_en: "I can review and consolidate [grammar category] patterns from this unit"
    can_do_cn: "我能够复习和巩固本单元的[语法类别]相关知识"
    grammar_focus_en: "Review of: [all grammar sub-categories from the unit]"
    grammar_focus_cn: "复习：[单元所有语法子类别]"
    key_vocabulary: "word1, word2, ..." (review vocab from the lesson)
    scenario_en: "Practice using [grammar] in varied contexts"
    scenario_cn: "在不同语境中练习使用[语法]"
    expected_output_en: "Demonstrate mastery of [grammar patterns] through mixed exercises"
    expected_output_cn: "通过综合练习展示对[语法模式]的掌握"
    lesson_type: "review"
    ```

  - For Chinese translations: Use natural, learner-friendly Chinese. Avoid machine-translation style.
  - For scenario generation: Make scenarios relevant to Chinese learners' daily life (e.g., ordering food → 在餐厅点餐, not just "at a restaurant")
  - Process: Query all lesson data, generate summaries (may use LLM for Chinese translation and scenario creation), INSERT into lesson_summaries

  **Must NOT do**:
  - Don't leave any lesson without a summary (must be 747 rows)
  - Don't generate identical summaries for different lessons
  - Don't use machine-translation-style Chinese (要自然地道的中文)
  - Don't include HTML or markdown in summary fields — plain text only

  **Recommended Agent Profile**:
  - **Category**: `ultrabrain`
    - Reason: Complex generation task — must synthesize 4 data sources per lesson, generate bilingual content, handle 747 lessons systematically
  - **Skills**: [`efa-db`]
    - `efa-db`: Database connection for batch data retrieval and insertion

  **Parallelization**:
  - **Can Run In Parallel**: NO
  - **Parallel Group**: Wave 3 (sequential)
  - **Blocks**: Task 7
  - **Blocked By**: Tasks 2 (table exists), 3 (module context), 4 (lesson titles), 5 (GSE objectives)

  **References**:

  **Data Query for Generation** (single query to get all lesson data):
  ```sql
  SELECT l.id as lesson_id, l.title, l.lesson_type, l.sort_order,
         u.title as unit_title, u.grammar_super_category, u.grammar_sub_category,
         cl.code as cefr_level,
         m.name_en as module_name_en, m.name_cn as module_name_cn,
         glo.descriptor as gse_descriptor, glo.skill as gse_skill,
         string_agg(DISTINCT eg.can_do_statement, ' | ') as grammar_can_dos,
         string_agg(DISTINCT eg.guideword, ' | ') as grammar_guidewords,
         string_agg(DISTINCT eg.sub_category, ' | ') as grammar_sub_cats,
         string_agg(DISTINCT gv.word, ', ') as vocabulary_words,
         string_agg(DISTINCT LEFT(gv.definition, 60), '; ') as vocab_definitions
  FROM lessons l
  JOIN units u ON l.unit_id = u.id
  JOIN cefr_levels cl ON u.cefr_level_id = cl.id
  LEFT JOIN modules m ON u.module_id = m.id
  LEFT JOIN gse_learning_objectives glo ON l.gse_learning_objective_id = glo.id
  LEFT JOIN lesson_grammar lg ON lg.lesson_id = l.id
  LEFT JOIN egp_grammar_items eg ON lg.egp_grammar_item_id = eg.id
  LEFT JOIN lesson_vocabulary lv ON lv.lesson_id = l.id
  LEFT JOIN gse_vocabulary gv ON lv.gse_vocabulary_id = gv.id
  GROUP BY l.id, l.title, l.lesson_type, l.sort_order, u.title, u.grammar_super_category, u.grammar_sub_category, cl.code, m.name_en, m.name_cn, glo.descriptor, glo.skill
  ORDER BY cl.sort_order, u.sort_order, l.sort_order;
  ```

  **Acceptance Criteria**:

  - [ ] `SELECT COUNT(*) FROM lesson_summaries` returns 747
  - [ ] `SELECT COUNT(*) FROM lesson_summaries WHERE can_do_en IS NULL OR can_do_en = ''` returns 0
  - [ ] `SELECT COUNT(*) FROM lesson_summaries WHERE can_do_cn IS NULL OR can_do_cn = ''` returns 0
  - [ ] `SELECT COUNT(*) FROM lesson_summaries WHERE grammar_focus_en IS NULL` returns 0
  - [ ] `SELECT COUNT(*) FROM lesson_summaries WHERE grammar_focus_cn IS NULL` returns 0
  - [ ] `SELECT lesson_type, COUNT(*) FROM lesson_summaries GROUP BY lesson_type` returns learning=632, review=115
  - [ ] `SELECT COUNT(DISTINCT can_do_en) FROM lesson_summaries` is >= 700 (most summaries unique)
  - [ ] No orphan lessons: `SELECT l.id FROM lessons l LEFT JOIN lesson_summaries ls ON l.id = ls.lesson_id WHERE ls.id IS NULL` returns 0

  **Agent-Executed QA Scenarios:**

  ```
  Scenario: Verify summary quality for A1 sample
    Tool: Bash (psql via Docker)
    Steps:
      1. Run: SELECT ls.can_do_en, ls.can_do_cn, ls.grammar_focus_en, ls.grammar_focus_cn, ls.scenario_en, ls.scenario_cn, ls.key_vocabulary FROM lesson_summaries ls JOIN lessons l ON ls.lesson_id = l.id JOIN units u ON l.unit_id = u.id WHERE u.cefr_level_id = 1 LIMIT 5
      2. Assert: can_do_en starts with "I can"
      3. Assert: can_do_cn is natural Chinese (not machine translation style)
      4. Assert: grammar_focus matches the unit's grammar category
      5. Assert: key_vocabulary contains actual English words
    Expected Result: High-quality bilingual summaries
    Evidence: Sample output for manual quality check

  Scenario: Verify review lesson summaries are distinct
    Tool: Bash (psql via Docker)
    Steps:
      1. Run: SELECT ls.can_do_en, ls.grammar_focus_en, ls.lesson_type FROM lesson_summaries ls WHERE ls.lesson_type = 'review' LIMIT 10
      2. Assert: All contain "review" or "consolidate" language
      3. Assert: grammar_focus references the unit's overall grammar topic
    Expected Result: Review summaries are correctly templated
    Evidence: Sample review summaries

  Scenario: Verify bilingual completeness
    Tool: Bash (psql via Docker)
    Steps:
      1. Run: SELECT COUNT(*) FROM lesson_summaries WHERE can_do_cn = '' OR grammar_focus_cn = '' OR scenario_cn = '' OR expected_output_cn = ''
      2. Assert: 0 (no empty Chinese fields)
      3. Run: SELECT COUNT(*) FROM lesson_summaries WHERE can_do_en = '' OR grammar_focus_en = '' OR scenario_en = '' OR expected_output_en = ''
      4. Assert: 0 (no empty English fields)
    Expected Result: All bilingual fields populated
    Evidence: Count output
  ```

  **Commit**: YES
  - Message: `feat(course): generate bilingual lesson summaries for all 747 lessons`
  - Files: Generation script + SQL inserts
  - Pre-commit: Run completeness checks

---

- [x] 7. Final Integrity Verification — End-to-End Check

  **What to do**:
  - Run comprehensive verification to ensure all changes are correct and no data was corrupted
  - Check list:
    1. Row counts: units=115, lessons=747, lesson_grammar entries preserved, lesson_vocabulary entries preserved
    2. CEFR alignment: Grammar items still match lesson CEFR levels
    3. Module completeness: All units mapped, no empty modules
    4. GSE linking: All learning lessons have objectives, level-correct
    5. Titles: No generic titles remain
    6. Summaries: All 747 populated, bilingual, type-correct
    7. Existing FK relationships intact

  **Must NOT do**:
  - Don't modify any data in this task — verification only
  - Don't create any new tables or columns

  **Recommended Agent Profile**:
  - **Category**: `quick`
    - Reason: Pure verification — run a battery of SQL queries and check results
  - **Skills**: [`efa-db`]
    - `efa-db`: Database connection

  **Parallelization**:
  - **Can Run In Parallel**: NO
  - **Parallel Group**: Post-wave (sequential, final)
  - **Blocks**: None (final task)
  - **Blocked By**: All previous tasks

  **References**:
  - All acceptance criteria from Tasks 1-6

  **Acceptance Criteria**:

  - [ ] All verification queries from Tasks 1-6 pass
  - [ ] `SELECT COUNT(*) FROM units` = 115
  - [ ] `SELECT COUNT(*) FROM lessons` = 747
  - [ ] `SELECT COUNT(*) FROM lesson_grammar` = original count (verify unchanged)
  - [ ] `SELECT COUNT(*) FROM lesson_vocabulary` = original count (verify unchanged)
  - [ ] `SELECT COUNT(*) FROM modules` = 60-72
  - [ ] `SELECT COUNT(*) FROM lesson_summaries` = 747
  - [ ] Zero cross-CEFR-level contamination in grammar assignments
  - [ ] Zero NULL module_ids on units
  - [ ] Zero NULL GSE objectives on learning lessons
  - [ ] Zero generic titles remaining

  **Agent-Executed QA Scenarios:**

  ```
  Scenario: Full integrity verification battery
    Tool: Bash (psql via Docker)
    Steps:
      1. Run all row count checks (units, lessons, lesson_grammar, lesson_vocabulary, modules, lesson_summaries)
      2. Run CEFR alignment check for grammar
      3. Run module completeness check
      4. Run GSE linking check
      5. Run title quality check
      6. Run summary completeness check
      7. Run FK integrity spot check (sample JOINs across all tables)
    Expected Result: All 7 verification categories PASS
    Evidence: Complete verification report output

  Scenario: Before/after comparison
    Tool: Bash (psql via Docker)
    Steps:
      1. Compare key metrics: lesson_grammar count, lesson_vocabulary count, unit count, lesson count
      2. Assert: All preserved counts match pre-change values (lesson_grammar=1298, lesson_vocabulary=5017)
    Expected Result: Zero data loss
    Evidence: Comparison output
  ```

  **Commit**: NO (verification only)

---

## Commit Strategy

| After Task | Message | Files | Verification |
|------------|---------|-------|--------------|
| 1 | `feat(course): design module taxonomy for 6 CEFR levels` | Taxonomy document | Completeness check |
| 2 | `feat(schema): create modules and lesson_summaries tables, extend units and lessons` | DDL | Table existence + FK checks |
| 3 | `feat(course): populate modules and map all 115 units` | SQL inserts/updates | Module completeness + CEFR alignment |
| 4 | `feat(course): replace generic lesson titles with descriptive grammar-based titles` | SQL updates | Title quality checks |
| 5 | `feat(course): link GSE learning objectives to all units and lessons` | SQL updates / script | Cross-level check |
| 6 | `feat(course): generate bilingual lesson summaries for all 747 lessons` | Generation script + SQL | Completeness + quality |
| 7 | (no commit - verification only) | — | Full integrity report |

---

## Success Criteria

### Verification Commands
```bash
# Row count preservation
docker run --rm -e PGPASSWORD='12345678zWD..' postgres:16-alpine psql -h 111.229.142.51 -U myuser -d efa_dev_db -c "
SELECT 'units' as tbl, COUNT(*) FROM units
UNION ALL SELECT 'lessons', COUNT(*) FROM lessons
UNION ALL SELECT 'modules', COUNT(*) FROM modules
UNION ALL SELECT 'lesson_summaries', COUNT(*) FROM lesson_summaries
UNION ALL SELECT 'lesson_grammar', COUNT(*) FROM lesson_grammar
UNION ALL SELECT 'lesson_vocabulary', COUNT(*) FROM lesson_vocabulary;"
-- Expected: units=115, lessons=747, modules=60-72, lesson_summaries=747, lesson_grammar=1298, lesson_vocabulary=5017

# No orphan units
docker run --rm -e PGPASSWORD='12345678zWD..' postgres:16-alpine psql -h 111.229.142.51 -U myuser -d efa_dev_db -c "SELECT COUNT(*) FROM units WHERE module_id IS NULL;"
-- Expected: 0

# No generic titles
docker run --rm -e PGPASSWORD='12345678zWD..' postgres:16-alpine psql -h 111.229.142.51 -U myuser -d efa_dev_db -c "SELECT COUNT(*) FROM lessons WHERE title ~ '— Lesson [0-9]+$';"
-- Expected: 0

# Complete summaries
docker run --rm -e PGPASSWORD='12345678zWD..' postgres:16-alpine psql -h 111.229.142.51 -U myuser -d efa_dev_db -c "SELECT COUNT(*) FROM lesson_summaries WHERE can_do_en IS NOT NULL AND can_do_cn IS NOT NULL;"
-- Expected: 747
```

### Final Checklist
- [x] All "Must Have" present (modules, GSE links, titles, summaries)
- [x] All "Must NOT Have" absent (no data loss, no cross-level contamination, no unchanged titles)
- [x] Grammar CEFR alignment preserved
- [x] All 747 lessons have bilingual summaries
- [x] Module-to-unit mapping is complete and level-consistent

---

## Phase 2 Scope (NOT in this plan — future work)

For reference, Phase 2 will address:
1. **Vocabulary redistribution**: Replace random vocab with scenario-coherent selections (3-5 new + 2-3 review per lesson)
2. **vocabulary_pool population**: Enable spaced repetition across modules
3. **Extension reading rebalancing**: Address B2/C1 skew, add more C2 content
4. **English course entity**: Create a proper course row in `courses` table linking to modules
5. **Multiple learner paths**: "Speak for life" (scenario-first) vs "Grammar for tests" (form-first)
6. **Enhanced lesson types**: Add practice/assessment lessons beyond learning/review
