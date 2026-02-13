# Issues

## 2026-02-11 - Task 1 constraint conflict

- Plan requires both `8-12 modules per CEFR level` and `>=2 units per module`.
- With current inventory, A1 has 12 units (max 6 modules at >=2 each) and C2 has 14 units (max 7 modules at >=2 each).
- This makes strict 8-12 per level infeasible for A1/C2 without violating minimum module size or changing unit inventory.
- Current working resolution in artifact: feasible mapping (`A1=6, A2=8, B1=10, B2=9, C1=8, C2=7`) pending explicit override.

## 2026-02-11 - Task 5 grammar-to-GSE signal sparsity

- Most speaking/writing learning objectives are communicative and do not expose explicit grammar-category labels.
- To avoid non-deterministic selection, matching relied on reproducible token-overlap scoring enriched by `gse_grammar` text joined via `source_id`.
- This keeps CEFR correctness strict but may still produce broad communicative descriptors for niche grammar lessons at higher CEFR bands.

## 2026-02-11 - Task 3 ReadOnly user auth failure

- `ReadOnlyAdminEfa0201` password authentication fails on `efa_dev_db`. All Task 3 operations used `myuser` instead.
- Not a blocker (Task 3 requires write access anyway), but downstream read-only queries should use `myuser` until the read-only credential is fixed or verified.

## 2026-02-11 - Task 6 templating interpolation issue (resolved)

- Initial write used malformed string concatenation where lesson_title and unit_title tokens rendered literally in can_do_en.
- Resolved by regenerating and upserting with deterministic quote_literal(...) interpolation; post-fix uniqueness check passed (distinct can_do_en = 747).

## 2026-02-11 - Final DoD modules count constraint (documented blocker)

- Remaining unchecked DoD line requires `modules` count in `60-72`.
- This conflicts with enforced design constraints already implemented and verified: 115 units total and `>=2 units/module`.
- Maximum feasible modules under `>=2 units/module` is `floor(115/2)=57`; current pedagogically grouped mapping uses 48 modules.
- Execution retained structural integrity constraints and marked this as a documented exception blocker.
