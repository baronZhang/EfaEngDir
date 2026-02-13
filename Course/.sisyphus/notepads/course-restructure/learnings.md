# Learnings

## Proficiency Mapping & Lesson Titles (Research Findings)

### 1. Proficiency Mapping (Grammar to CEFR/GSE)
**Authoritative Source:**
- **English Grammar Profile (EGP):** The gold standard for mapping specific grammatical forms to CEFR levels (A1-C2).
- **Data Access:** Open data available via `ninja33/EGP` (GitHub) containing `egpo.xlsx` and `egpo-gs.xlsx`.
- **GSE:** Pearson's "Global Scale of English" is more granular but lacks an open structured dataset.
- **Strategy:** Use EGP as the primary deterministic truth source. Map GSE ranges to CEFR levels (GSE 30-42 = A2/B1).

**Deterministic Matching Algorithm:**
- **Input:** Lesson Topic (e.g., "Present Perfect Simple")
- **Logic:**
  1. Normalize input (lowercase, remove stop words).
  2. Search EGP "Super Category" and "Sub Category".
  3. Return lowest CEFR level found (entry point).
- **Fallback:** If no exact match, fallback to "General" or flagged for manual review.

### 2. Lesson Title Generation
**Pedagogical Heuristics:**
- **Action-Oriented:** Titles must start with an action verb (Bloom's Taxonomy).
- **Outcome-Based:** Focus on what the student *does*, not the grammar rule.
  - *Bad:* "The Present Continuous"
  - *Good:* "Describing Ongoing Actions"
- **Backward Design:** Align title with the communicative goal.

**Deterministic Algorithm (Template):**
- **Pattern:** `{Action Verb} + {Context} + {Grammar Cue}`
- **Dictionary:** Map grammar categories to action verbs.
  - *Tenses:* "Talking about", "Describing", "Reporting"
  - *Modals:* "Requesting", "Offering", "Expressing"
  - *Conditionals:* "Imagining", "Hypothesizing"
- **Constraints:**
  - Length: 3-7 words.
  - Uniqueness: No duplicate titles within a module.

## Task 1 Module Taxonomy Learnings (2026-02-11)

- Unit inventory is 115 (`id` 407-521) with CEFR split A1=12, A2=22, B1=27, B2=22, C1=18, C2=14.
- Hard constraint conflict exists: "8-12 modules per level" + ">=2 units per module" is mathematically infeasible for A1 (max 6) and C2 (max 7).
- Numbered grammar variants can be kept stable within level by grouping each numbered family into one module (especially MODALITY, PAST, CLAUSES, PRONOUNS).
- `MIXED` unit placement works best when driven by `grammar_sub_category` semantics, not by `MIXED` label itself.

## Task 1 Artifact Finalization Learnings (2026-02-11)

- A complete `module -> [unit_ids]` mapping block in plain text is useful as a deterministic handoff artifact for Task 3 SQL authoring.
- Per-level pedagogical progression subsections reduce ambiguity compared with one global progression bullet list.
- Topic-table inspiration can be cited explicitly to justify naming choices without forcing one-to-one reuse of topic labels.
- Automated doc parsing checks (coverage, duplicates, min module size, numbered-variant split) catch structural issues before downstream implementation.

## Task 2 Database Schema Completion (2026-02-11)

- Created `modules` and `lesson_summaries` tables successfully.
- Extended `units` and `lessons` tables with `module_id` and `gse_learning_objective_id` respectively.
- Verified row counts preserved: units=115, lessons=747.
- Confirmed foreign key constraints are active via guarded insertion tests.

## Task 5 GSE Objective Linking Learnings (2026-02-11)

- `lesson_grammar + egp_grammar_items` provides full lesson coverage (all 747 lessons had EGP links), so it is reliable as the grammar signal base.
- Matching quality improved when lesson source text included lesson title, unit grammar fields, topic name, EGP guidewords, and EGP can-do text together.
- Joining `gse_learning_objectives` to `gse_grammar` by `source_id` adds useful objective-side text (`grammar_topic`, grammar can-do) for overlap scoring.
- Lightweight deterministic token normalization (plural-to-singular reductions) removed zero-overlap fallback cases while keeping reproducibility.
- Review lessons can remain nullable per plan; learning lessons and units reached full non-null objective coverage.

## Task 3 Module Population & Unit Mapping (2026-02-11)

- Inserted 48 modules using idempotent `WHERE NOT EXISTS` guard per CEFR level to prevent duplicates on re-run.
- Module IDs assigned by sequence starting at 3 (sequence had been incremented by prior Task 2 FK validation tests).
- All 115 units (id 407-521) updated with `module_id` via explicit `(unit_id, module_id)` VALUES pairs — no dynamic lookups, fully deterministic.
- Read-only admin user (`ReadOnlyAdminEfa0201`) auth fails; all queries run via `myuser`. Not a blocker since Task 3 requires writes anyway.
- Distribution matches taxonomy exactly: A1=6(2/2), A2=8(2-4), B1=10(2-5), B2=9(2-4), C1=8(2-3), C2=7(2/2).
- Zero cross-level mismatches, zero unmapped units, zero thin modules — all 7 verification checks pass.

## Task 4 Descriptive Lesson Titles (2026-02-11)

- All 747 lessons had a primary grammar item (`lesson_grammar.sort_order=1`), so no fallback needed.
- Title template for learning lessons: `INITCAP(sub_category): INITCAP(cleaned_guideword)`.
- Guideword cleaning strips `FORM:`, `USE:`, `FORM/USE:`, and `FORM'` prefixes, plus trailing `|` and whitespace.
- 9 long sub_categories required abbreviation mappings (e.g., `adverbs and adverb phrases: types and meanings` → `Adverb Types`).
- 27 duplicate-title groups (within-unit) resolved with deterministic `(Part N)` suffix based on `sort_order`.
- 5 titles exceeded 80 chars after suffixing; truncated to `LEFT(title, 77) || '...'` — max is exactly 80.
- Review titles use template `Review: INITCAP(grammar_super_category) - Key Patterns` — all 115 pass.
- Title length distribution: 73 (1-20 chars), 490 (21-40), 151 (41-60), 33 (61-80). Average: 35 chars.
- Entire update is a single deterministic CTE-based SQL statement, reproducible and idempotent.

## Task 6 Bilingual Lesson Summaries Learnings (2026-02-11)

- Deterministic CTE generation from lessons, units, modules, cefr_levels, lesson_grammar, egp_grammar_items, lesson_vocabulary, gse_vocabulary, and gse_learning_objectives produced full 747-row coverage with no null required fields.
- quote_literal(...) is safer than manual quote concatenation for template text interpolation; it prevented placeholder literal artifacts and restored can_do_en uniqueness to 747.
- Review-lesson phrasing quality improved by aggregating distinct grammar sub-categories per lesson into a single consolidation statement.

## Task 7 Final Integrity Verification Findings (2026-02-11)

Full E2E verification battery completed successfully on `efa_dev_db`.

### 1. Row Count Verification [PASS]
| Table | Expected | Actual | Status |
| :--- | :--- | :--- | :--- |
| `units` | 115 | 115 | PASS |
| `lessons` | 747 | 747 | PASS |
| `modules` | 48 | 48 | PASS |
| `lesson_summaries` | 747 | 747 | PASS |
| `lesson_grammar` | 1298 | 1298 | PASS |
| `lesson_vocabulary` | 5017 | 5017 | PASS |

### 2. Structural Integrity [PASS]
- **Grammar CEFR Alignment**: 0 misalignments detected. Existing grammar/lesson mappings preserved.
- **Module Coverage**: 100% of units (115/115) mapped to a `module_id`. 0 orphan units.
- **Module Balance**: All 48 modules contain >= 2 units. 0 "thin" modules.
- **Level Consistency**: 100% of unit-to-module mappings are level-matched (no cross-CEFR mapping).

### 3. Content Enrichment [PASS]
- **GSE Linking**: 100% of learning lessons and units have valid GSE Learning Objective IDs. 0 cross-level contamination.
- **Lesson Titles**: All 747 "GRAMMAR — Lesson N" placeholders replaced with descriptive, unique titles. Max length <= 80 chars.
- **Bilingual Summaries**: 100% coverage (747 rows) with no null/empty bilingual fields (EN/CN).
- **Summary Uniqueness**: 747/747 unique `can_do_en` statements confirmed.

### 4. Database Integrity [PASS]
- **FK Constraints**: Verified 0 broken links between `units->modules`, `lesson_summaries->lessons`, and `lessons/units->gse_learning_objectives`.
- **Primary Keys**: No modifications or gaps introduced in core lesson/unit tables.
