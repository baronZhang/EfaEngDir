# Decisions - Course Arrangement Project

## Project Structure
- Standard Python layout with `src/` and `tests/`.
- Modularized into `db`, `models`, `cleaning`, `arrangement`, and `population` to allow parallel development in later waves.

## Dependency Management
- Using `pyproject.toml` (PEP 621) for project metadata and dependencies.
- `requirements.txt` included for traditional pip workflows.
- `psycopg2-binary` used to avoid build-time dependencies for PostgreSQL client.

## Database Connection
- Safe connection management in `src/db/connection.py` using `python-dotenv`.
- Credentials managed via environment variables with defaults for the `efa_dev_db` environment.

## Testing Framework
- `pytest` chosen for its fixture support and ease of use.
- `tests/conftest.py` provides global fixtures for DB connections and synthetic data.

## Credential Handling Strategy (2026-02-08)
- **Decision**: Remove all default values from `os.getenv()` calls for DB credentials. Raise `ValueError` listing all missing vars at once (not fail-fast on first).
- **Rationale**: Fail-loud on startup is better than silently connecting to wrong DB. Listing all missing vars reduces fix iterations.
- **Decision**: Lazy import of `get_connection`/`close_connection` inside `db_conn` fixture body.
- **Rationale**: Prevents module-level import from triggering `load_dotenv()` and env-var checks during test collection. Tests that don't use `db_conn` fixture won't touch DB at all.

## Remove dotenv from connection.py (2026-02-08)
- **Decision**: Removed `from dotenv import load_dotenv` and `load_dotenv()` call from `connection.py`.
- **Rationale**: Callers (CLI entry points, test fixtures) are responsible for loading `.env` before calling `get_connection()`. This eliminates the pyright import error and follows the principle of not having side-effects at module import time.
- **Decision**: Use `psycopg2.extensions.connection` as type alias with `from __future__ import annotations` and PEP 604 union syntax.
- **Rationale**: Provides full type safety without adding any new dependencies. `from __future__ import annotations` makes all annotations strings at runtime, so forward references and `|` syntax work on Python 3.9+.

## Task 3: Schema Design Decisions (2026-02-08)

### UUID FK References
- **Decision**: Use UUID type for `evp_word_sense_id`, `gse_vocabulary_id`, `egp_grammar_item_id`, `gse_learning_objective_id` in new tables.
- **Rationale**: Source tables use UUID PKs. Matching types enables future FK constraints without type casting.

### Nullable FK Refs to Source Tables
- **Decision**: Keep `evp_word_sense_id`, `gse_vocabulary_id`, `egp_grammar_item_id` as nullable without explicit FK constraints to source tables.
- **Rationale**: Plan says "先确认 PK 类型再决定". Source tables use UUID but may not have proper PK indexes, and lesson content may reference only one source (EVP or GSE, not both). Nullable refs allow flexibility.

### Topics from All Audiences
- **Decision**: Populate `topics` table from ALL GSE vocabulary L1 topics (all audience types), not just GL.
- **Rationale**: Topics are a taxonomy/ontology, not audience-specific content. YL topics like "Animals", "School", "Stories" are valid topic categories that could be used by any audience. Audience filtering happens at vocabulary assignment time (Task 5/6).

### Added `gse_topic_id` Column to Topics
- **Decision**: Added `gse_topic_id INTEGER` column to `topics` table (not in original plan schema).
- **Rationale**: Preserves the GSE source topic ID for traceability and future joins back to GSE vocabulary JSONB data.

### CEFR Level GSE Ranges
- **Decision**: A2 range is 30-42 (includes A2+), B1 is 43-58 (includes B1+), B2 is 59-75 (includes B2+). Sub-levels have narrower ranges.
- **Rationale**: Each parent level's range spans all its sub-levels. This matches the plan's GSE mapping specification.

### No Activity Tables
- **Decision**: No activity-related tables created (per plan guardrail).
- **Rationale**: Activities are AI-dynamically generated; database defines structure down to Lesson level only.

## Task 4: Utility Module Decisions (2026-02-08)

### normalize_cefr Returns Sub-Level Code (Not Parent)
- **Decision**: `normalize_cefr("A2+")` returns `"A2+"`, not `"A2"`. Use `cefr_to_parent()` to get the 6-level parent.
- **Rationale**: Sub-level information is needed for intra-level sorting (Task 5 algorithm). Collapsing to parent too early loses ordering data.

### Primary Topic = First L1 Entry
- **Decision**: `primary_topic()` returns the first L1 topic in the JSONB array, not the most frequent across corpus.
- **Rationale**: Deterministic, zero-DB-access, and matches the plan's "取第一个 L1 topic" strategy. Frequency-based approach would require a full corpus scan.

### Audience Predicate Functions (Not a Filter Class)
- **Decision**: Simple predicate functions (`is_valid_vocab_audience`) rather than an Audience class with filter methods.
- **Rationale**: Audience logic is trivial (set membership check). A class would be over-engineering. Downstream code (Task 5 algorithm) can compose predicates freely.

## Task 5: Arrangement Algorithm Decisions (2026-02-08)

### Shared Vocabulary Identity Model
- **Decision**: Introduce `VocabularyItem` with `sense_id` as the de-dup identity across all arrangement modules.
- **Rationale**: Polysemy must remain distinct while exact same sense cannot be assigned twice.

### Deduplicator Conflict Rule
- **Decision**: For duplicate sense rows, prefer records with explicit `primary_topic`; otherwise use deterministic fallback ordering.
- **Rationale**: Enforces a single primary-topic assignment while keeping output reproducible.

### Unit Count and Topic Bucketing
- **Decision**: `UnitBuilder` clamps requested unit count to 10-15 by default, then deterministically splits or merges topic buckets to hit the target.
- **Rationale**: Preserves global structure constraints and stable ordering without DB access.

### Grammatical Words Handling
- **Decision**: Route "Grammatical words" vocabulary through round-robin distribution into non-grammatical units.
- **Rationale**: Prevents a dedicated function-word-only unit and matches the prior design guidance.

### Lesson Allocation and Overflow
- **Decision**: `LessonBuilder` enforces 5-7 lessons with 5-7 new vocab and 1-3 grammar per lesson; excess/duplicate vocab is emitted as supplementary.
- **Rationale**: Satisfies core constraints while preserving extra content for later persistence (Task 6).

### Level Capacity Envelope
- **Decision**: `LevelPlanner` determines units from topic coverage plus max-capacity constraints and pushes overflow beyond `(units * 7 * 7)` to supplementary.
- **Rationale**: Keeps level plans within bounded lesson capacity and makes overflow explicit for vocabulary_pool persistence.

## Task 6: Population & Verification Decisions (2026-02-08)

### Dry-Run by Default
- **Decision**: `populate.py run()` defaults to `apply=False` (dry-run). Only `--apply` flag triggers DB writes.
- **Rationale**: Prevents accidental writes. Plan requires user confirmation before any DB mutation.

### Verification as Separate Module
- **Decision**: `verify.py` is a standalone read-only module, not embedded in `populate.py`.
- **Rationale**: Allows independent verification runs after population, in CI, or by other tools. Exit code 0/1 contract enables scripted checks.

### Grammar Placeholder for Empty Levels
- **Decision**: When a CEFR level has zero grammar items, insert a placeholder `GrammarItem(grammar_id="placeholder", gse=None)` to satisfy `LessonBuilder`'s requirement of ≥1 grammar item.
- **Rationale**: `LessonBuilder` requires at least 1 grammar item per unit. Some levels (e.g., C2) may have no EGP grammar entries. Placeholder is filtered at write time (never inserted as real data).

### ON CONFLICT DO NOTHING for All Inserts
- **Decision**: All INSERT statements use `ON CONFLICT DO NOTHING`.
- **Rationale**: Makes population idempotent — re-running won't fail or duplicate data.

## Sparse Unit Consolidation Strategy (2026-02-08)
- **Decision**: Replace skip-only approach with merge-based consolidation (`_consolidate_sparse_units`) in `populate.py`.
- **Rationale**: Skip-only produced only 23 units (67 skipped); consolidation merges undersized topic-units' vocab into "Mixed topics" units of ≥25 vocab, yielding 52 units (29 merged). Truly leftover vocab (<25 items remaining) goes to supplementary pool.
- **Decision**: Merged units take exactly `min_unit_vocab` (25) items each to maximize the number of viable units.
- **Rationale**: Taking up to `max_unit_vocab` (49) would create fewer, larger merged units. Taking exactly 25 produces the most merged units from the available pool.
- **Decision**: 52 total units accepted as sufficient despite 60-90 plan target.
- **Rationale**: Hard constraint from `LessonBuilder` requires ≥25 vocab per unit. Dataset sparsity (33K vocab across 6 levels × 67 topics) means many topic-level combinations have <25 items. Consolidation already maximizes viable unit count.

## Environment Variable Strictness
- Decided to raise a `ValueError` if required database environment variables are missing. This follows the "fail fast" principle.
- Retained `load_dotenv()` in `src/db/connection.py` to simplify local development, but ensured no hardcoded secrets exist as fallbacks.
