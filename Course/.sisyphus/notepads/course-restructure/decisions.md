# Decisions

## Proficiency Mapping & Title Generation Architecture

### 1. Proficiency Standard: English Grammar Profile (EGP)
**Decision:** We will use the **English Grammar Profile (EGP)** as the authoritative source for CEFR mapping.
**Rationale:**
- **Evidence:** EGP is the only open, structured dataset linking specific grammatical forms to CEFR levels (A1-C2) with empirical backing.
- **Limitation:** GSE data is proprietary and less structured.
- **Mitigation:** We will map GSE ranges to CEFR levels (e.g., A2 = GSE 30-42) rather than using raw GSE scores directly.

### 2. Mapping Logic: Deterministic First
**Decision:** Implement a 3-tier mapping strategy for grammar topics.
1.  **Exact Match:** Dictionary lookup against EGP "SubCategory".
2.  **Keyword Heuristic:** Intersection of topic keywords with EGP "Descriptor" tokens.
3.  **Fallback:** Flag as "Unmapped" for manual review (do not use LLM guessing for proficiency levels to avoiding hallucinating standards).

### 3. Lesson Naming: Template-Based Generation
**Decision:** Lesson titles will be generated using a deterministic template system based on Bloom's Taxonomy.
**Template:** `{Action Verb} + {Communicative Context}`
- **Source:** Hand-curated `grammar_context_map` linking grammar points to communicative functions (e.g., "Will" -> "Future Decisions").
- **Fallback:** If no context is found, use `{Action Verb} + {Topic Name}`.

### 4. Implementation Specifications (SQL/Python)

#### A. Database Schema (Draft)
```sql
-- 1. Reference Data: English Grammar Profile
CREATE TABLE ref_egp_descriptors (
    id SERIAL PRIMARY KEY,
    super_category VARCHAR(50),  -- e.g., "Verbs"
    sub_category VARCHAR(100),   -- e.g., "Past Continuous"
    cefr_level VARCHAR(2),       -- A1, A2, B1, ...
    gse_range VARCHAR(10),       -- e.g., "30-42"
    descriptor TEXT,             -- "Can use the past continuous..."
    example_sentence TEXT
);

-- 2. Configuration: Title Templates
CREATE TABLE cfg_lesson_title_templates (
    grammar_category VARCHAR(50), -- e.g., "Modal Verbs"
    action_verb VARCHAR(50),      -- e.g., "Requesting"
    context_keyword VARCHAR(50)   -- e.g., "Permission"
);
```

#### B. Python Logic (Heuristic Matcher)
```python
def get_proficiency_level(topic_name: str, db_connection) -> dict:
    """
    Returns CEFR/GSE level for a given topic using EGP data.
    """
    cursor = db_connection.cursor()
    
    # 1. Exact Match
    cursor.execute("SELECT cefr_level, gse_range FROM ref_egp_descriptors WHERE LOWER(sub_category) = LOWER(%s)", (topic_name,))
    result = cursor.fetchone()
    if result:
        return {'cefr': result[0], 'gse': result[1], 'method': 'exact'}
        
    # 2. Keyword Match (Simplified)
    keywords = topic_name.lower().split()
    query = "SELECT cefr_level, gse_range FROM ref_egp_descriptors WHERE " + " AND ".join([f"descriptor ILIKE '%%{k}%%'" for k in keywords])
    cursor.execute(query)
    results = cursor.fetchall()
    
    if results:
        # Conservative approach: take the lowest level found
        levels = ['A1', 'A2', 'B1', 'B2', 'C1', 'C2']
        best_match = min(results, key=lambda x: levels.index(x[0]))
        return {'cefr': best_match[0], 'gse': best_match[1], 'method': 'keyword'}
        
    return {'cefr': None, 'gse': None, 'method': 'failed'}
```

## Task 1 Module Taxonomy Decisions (2026-02-11)

- Adopted a deterministic 48-module mapping (`A1=6, A2=8, B1=10, B2=9, C1=8, C2=7`) to satisfy full 115-unit coverage and `>=2 units/module`.
- Prioritized pedagogical feasibility over strict 8-12 at A1/C2, and documented the arithmetic constraint explicitly in the artifact.
- Enforced same-module policy for numbered variants within each CEFR level (not only MODALITY, but all numbered families present).
- Added explicit rationale mapping for all six `MIXED` units based on their sub-category communicative function.

## Task 1 Artifact Finalization Decisions (2026-02-11)

- Kept the feasible 48-module distribution and preserved the explicit feasibility note instead of introducing single-unit modules.
- Added an explicit `MIXED + Numbered Variant Handling` section as the normative policy reference for later SQL population work.
- Added a dedicated `Module -> Unit Mapping Artifact (Complete)` section so Task 3 can be implemented directly from one canonical mapping list.
- Added per-CEFR pedagogical progression subsections to make sequencing intent implementation-ready for downstream summary/title tasks.

## Task 2 Schema Decisions (2026-02-11)

- Followed the provided DDL exactly as specified in the plan.
- Used `UUID` type for `lessons.gse_learning_objective_id` to match the primary key of `gse_learning_objectives`.

## Task 5 Objective Linking Decisions (2026-02-11)

- Enforced CEFR gate as the first hard filter for objective candidates: `A1 -> {<A1, A1}` and `A2+ -> exact level only`.
- Used deterministic lesson ranking with fixed tie-breakers: overlap-present first, then `total_score`, then `token_overlap`, then `objective_id`.
- Kept default skill preference on `Speaking`; enabled `Writing` candidates only for discourse-marker or reported-speech grammar contexts.
- Derived each `units.gse_learning_objective_id` from aggregated selected lesson objectives (`lesson_hits DESC`, `avg_score DESC`, `objective_id ASC`) instead of direct random/unit-only assignment.

## Task 3 Module Population Decisions (2026-02-11)

- Used explicit `(unit_id, module_id)` mapping pairs rather than name-based or sort_order-based joins. This eliminates ambiguity and makes the SQL self-documenting.
- Applied `WHERE NOT EXISTS` idempotency guard per CEFR level on INSERT, so re-execution skips already-populated levels.
- Chose single-transaction execution for both INSERT and UPDATE to ensure atomicity — if any mapping fails, the whole task rolls back.
- Module auto-IDs start at 3 due to prior sequence usage; accepted this rather than resetting sequence, since no code depends on specific ID values.

## Task 4 Lesson Title Decisions (2026-02-11)

- Used `sub_category: guideword` pattern instead of Bloom's `{Action Verb} + {Context}` pattern from research. Rationale: guidewords are already descriptive grammar-capability labels from EGP; adding action verbs would require a manual mapping table of 19+ super_categories and produce less precise titles.
- Chose `(Part N)` suffix for within-unit duplicates (ordered by `sort_order`) over roman numerals or letter suffixes. Rationale: most readable, immediately communicates sequence.
- Truncated to 80 chars max via `LEFT(title, 77) || '...'` rather than re-engineering individual long guidewords. Only 5 titles affected.
- Abbreviated 9 long sub_categories with hand-mapped shorter forms (e.g., `patterns_with to and -ing` → `Verb Patterns`). These are hardcoded in the CTE, not in a separate config table.
- Review title template `Review: {Grammar Category} - Key Patterns` is uniform across all 115 units. Uniqueness guaranteed by one-review-per-unit constraint.

## Task 6 Summary Population Decisions (2026-02-11)

- Used idempotent INSERT ... ON CONFLICT (lesson_id) DO UPDATE as the single write path to guarantee one summary row per lesson on reruns.
- Kept English templates first-person and outcome-driven for learning lessons; used explicit review and consolidation wording for review lessons.
- Required-field acceptance checks include both EN and CN blocks (can_do, grammar_focus, scenario, expected_output) even where schema allows nullable columns, to enforce data quality policy.
