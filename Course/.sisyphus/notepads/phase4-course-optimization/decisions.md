
- **Explicit Type Alias**: Introduced `PoolPayload` alias for `tuple[int, int | None, str, str, int]` to resolve LSP errors and clarify data flow in `vocab_pool.py`.
- **Argument Grouping**: Switched to `add_mutually_exclusive_group()` for `--apply`/`--dry-run` flags to enforce clear intent in execution mode.

## Task 7: lesson_vocabulary complete rebuild (2026-02-11)

- Accepted the current `vocab_rebuild --apply` output as the executed rebuild baseline (`5034` rows) because destructive operation completed atomically with backup guard and no duplicate/order violations.
- Treat first-learning-lesson review deficits as a known algorithm/policy mismatch (no earlier words exist in-level). Recovery should be an explicit follow-up strategy decision: either allow first lesson `review_ct=0` in constraints, or seed first lesson reviews from prior CEFR level.
## Task 4 fix: first-lesson review exception (2026-02-11)

- **rev_lo=0 only for cefr_rank==1**: Applied the minimum exception narrowly — only the very first learning lesson per CEFR level gets relaxed review minimum. All other lessons keep strict bounds.
- **ROW_NUMBER over subquery**: Wrapped the existing aggregate query in a subquery to add `ROW_NUMBER()` since window functions cannot reference aggregate columns directly. The outer SELECT is a simple pass-through.
## Task 4 fix: review-from-earlier cross-unit ordering (2026-02-11)

- **Tuple comparison over composite column**: Used PostgreSQL row-value comparison `(u_sort, l_sort, l_id) >= (...)` instead of computing a single ordering column. Avoids schema changes and is idiomatic SQL.
- **Added l.id as stable tie-breaker**: Two lessons in the same unit with the same sort_order (shouldn't happen but defensive) are disambiguated by id.
## Task 9: Generate enhanced lesson rows (2026-02-11)

- **Practice+Task before review**: Inserted practice at `max_learning_sort+1` and task at `max_learning_sort+2`, then shifted review up by +2. This preserves the learning→practice→task→review sequence within each unit.
- **Assessment+Project at module boundary only**: Only the last unit (by `sort_order DESC`) in each module receives assessment and project lessons, placed after the review lesson.
- **Title convention**: `Practice: {unit_title}`, `Task: {unit_title}`, `Assessment: {module_name}`, `Project: {module_name}` — prefixed with type for easy filtering.
- **No vocab/grammar assignment**: Practice/task/assessment/project lessons created with no `lesson_vocabulary` or `lesson_grammar` rows — those are for downstream tasks (10/12) to handle.
## Task 10: Generate lesson_summaries for new lessons (2026-02-11)

- **SQL-first over Python generation**: Used pure SQL `INSERT...SELECT` instead of Python-side template rendering. This ensures atomic transactions, leverages DB-side string concatenation with contextual data (module names, CEFR levels, grammar sub-categories), and avoids round-trip overhead for 326 rows.
- **Template differentiation by scope**: Practice/task templates reference unit-level grammar; assessment/project templates reference module-level grammar. This mirrors the pedagogical hierarchy (unit drill → module evaluation).
- **Bilingual consistency**: EN fields use natural English phrasing ("I can practise..."); CN fields use pedagogical Chinese conventions with「」brackets for proper nouns and 级别 for levels.
- **key_vocabulary union strategy**: New lesson vocab is the deduplicated union of all learning-lesson vocab within scope, not a curated subset. This provides maximum coverage for practice/assessment scenarios.

## Task 12: Define and Populate 2 Learner Paths (2026-02-11)

- **Module ordering as sole path differentiator**: Both paths share identical lesson IDs, unit structure, and lesson ordering within units. Only module order within CEFR levels differs. This minimises data duplication while enabling distinct learning trajectories.
- **Scenario-first vs form-first ordering rationale**: "Speak for Life" prioritises communicative/topical modules (people, conversation, collaboration) before grammar-heavy ones. "Grammar for Tests" prioritises simpler grammatical forms (determiners, adjectives) before complex structures (clauses, modality).
- **Variant metadata only, no content**: `lesson_variants` stores `variant_type`, `practice_focus`, and `description` metadata — not actual lesson content. Content generation is deferred to downstream tasks or runtime.
- **DELETE+re-INSERT over UPSERT for path_nodes**: Since path_nodes have no natural unique key beyond (path_id, node_type, entity_id), a clean delete-and-rebuild within a single transaction is simpler and ensures ordering consistency.
- **230 variants per path**: Only `practice` (115) and `task` (115) lessons get variants. Learning, review, assessment, and project lessons are path-invariant.
