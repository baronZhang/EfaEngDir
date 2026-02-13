
## Schema & Data Integrity
- **Missing Migration**: Tables `extension_reading` and columns `units.grammar_super_category`, `lessons.topic_id` are missing from the DEV database. This blocks full verification and indicates Migration 004 needs to be applied.
- **Orphaned Grammar References**: 887 rows in `lesson_grammar` point to `egp_grammar_item_id`s that do not exist in `egp_grammar_items`. This implies a critical mismatch between the IDs loaded/used by `populate.py` and the IDs present in the database.
- **Topic Assignment Failure**: 72% of units (43/60) have no topic assigned, suggesting the topic selection logic in `populate.py` is falling back to default/empty values too often.

## Post-Repopulation Remaining Issues (Task 10 — 2026-02-09)

### Resolved
- ~~Missing Migration~~: Migration 004 applied. `extension_reading`, `grammar_super_category`, `grammar_sub_category`, `lessons.topic_id` all present.
- ~~Orphaned Grammar References~~: 0 orphans after fresh repopulation (was 887).

### Open (Non-Blocking)
- **Unit/Lesson Topic & Grammar Category Columns Not Populated**: `populate.py`'s `_SQL_INSERT_UNIT` omits `grammar_super_category`/`grammar_sub_category` (available in `UnitPlan`). `_SQL_INSERT_LESSON` omits `topic_id`. These are write-template gaps, not data gaps. Fix: update INSERT SQLs to include these columns from the payload objects.
- **79 Lessons With <5 Vocab (11%)**: Lessons at level extremes (especially C2) have fewer than 5 vocab items. Root cause: thin vocabulary pool at those sub-levels after deduplication. Mitigation: either relax the 5-7 constraint for edge levels or implement cross-level vocab borrowing.
- **C2 Extension Reading Very Thin**: Only 91 extension_reading rows at C2 vs 12924 at C1. Suggests GSE vocabulary at C2 is sparse in the clean view.
