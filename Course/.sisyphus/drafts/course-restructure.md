# Draft: EFA English Course Restructure & Lesson Summary Generation

## Requirements (confirmed)
- **Scope**: Full restructure — add module/theme layer, redistribute vocabulary, link GSE objectives, generate lesson summaries
- **Module Design**: New `modules` table above units, 12-18 life themes per CEFR level
- **Vocab Strategy**: Full redistribution — replace current random vocab with theme/scenario-matched, same CEFR level
- **Words Per Lesson**: 3-5 new words + 2-3 review words (down from 7 new)
- **Summary Storage**: New `lesson_summaries` table (separate from lessons.description)
- **Summary Format**: Bilingual structured — Can-Do(EN) + Chinese explanation + Grammar + Vocab + Output description
- **Execution**: MVP first — Phase 1 deliverable, with vocab redistribution in Phase 2

## Technical Decisions
- Keep existing grammar CEFR alignment (perfect, no changes needed)
- Keep existing CEFR vocab level gating (correct, no changes needed)
- Grammar-to-lesson mapping stays (EGP items well-assigned)
- Add presentation layer (modules) without breaking existing unit/lesson hierarchy

## Research Findings (Oracle Consultation)
- **Pedagogy**: Communicative/task-based + form-focused in context >> decontextualized grammar for engagement & retention
- **Optimal micro-lesson**: 1 primary GSE can-do + 1 scenario + 1 grammar focus + controlled vocab
- **Chinese market**: Learners want explicit grammar rules BUT attached to use-in-context
- **Vocab warning**: Pure topic word lists can cause interference if too semantically clustered; mix via spaced recycling
- **Highest priority**: (1) Link GSE objectives (2) Topic/scenario coherence (3) Fix vocab selection + recycling

## Current Data State
- 115 units, 747 lessons (632 learning + 115 review)
- 67 topics available in topics table
- GSE Learning Objectives: thousands available (L/R/S/W skills), 0 linked
- GSE Vocabulary: 41,402 entries; only 5,017 used in lessons (12%)
- EGP Grammar: 1,239 items; 1,239 assigned to lessons (100% minus ~59 unassigned)
- Extension Reading: 28,351 entries (heavily skewed to B2/C1)
- Lesson descriptions: 0/747 populated

## Scope Boundaries
- INCLUDE (Phase 1 / MVP):
  - Design and create `modules` table with theme assignments
  - Map units to modules
  - Link GSE learning objectives to units/lessons
  - Generate descriptive lesson titles
  - Create `lesson_summaries` table and populate for all 747 lessons
  - Script/procedure to generate bilingual structured summaries
  
- INCLUDE (Phase 2 / Later):
  - Full vocabulary redistribution (3-5 new + 2-3 review per lesson)
  - Populate vocabulary_pool for spaced repetition
  - Extension reading rebalancing
  - Multiple learner paths ("Speak for life" vs "Grammar for tests")

## Open Questions
- None remaining — all key decisions made
