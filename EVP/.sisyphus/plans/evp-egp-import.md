# EVP & EGP Data Import to efa_dev_db

## TL;DR

> **Quick Summary**: Download pre-scraped EVP vocabulary data (15,696 entries) and EGP grammar data (1,239 items) from GitHub repos, create 3 PostgreSQL tables in efa_dev_db, and import all data via Python scripts.
>
> **Deliverables**:
> - 3 new PostgreSQL tables: `evp_words`, `evp_word_senses`, `egp_grammar_items`
> - Python import script for EVP data (`import_evp.py`)
> - Python import script for EGP data (`import_egp.py`)
> - Verified data in efa_dev_db with exact count assertions
>
> **Estimated Effort**: Medium (~2 hours agent work)
> **Parallel Execution**: YES - 2 waves
> **Critical Path**: Task 1 (Download) -> Task 2 (DDL) -> Task 3 (EVP Import) + Task 4 (EGP Import) -> Task 5 (Verify)

---

## Context

### Original Request
User needs EVP (English Vocabulary Profile) and EGP (English Grammar Profile) data stored in efa_dev_db as the vocabulary/grammar classification backbone (CEFR levels A1-C2) for an AI English teaching application. Both datasets are currently only available for online lookup at englishprofile.org.

### Interview Summary
**Key Discussions**:
- englishprofile.org is a Bubble.io SPA -- direct scraping is complex and unnecessary
- Pre-scraped data exists on GitHub: EVP as JSON (impishian/englishprofile-go-scraper, Nov 2024) and EGP as Excel (ninja33/EGP)
- User confirmed: use pre-scraped data first, supplement with fresh scraping later if needed
- CEFR levels stored as VARCHAR, not ENUM (consistent with existing DB conventions)
- Script language: Python

**Research Findings**:
- EVP: 15,696 entries, 9,763 unique basewords. Same word appears at multiple CEFR levels/POS. Each entry has nested senses with definitions, examples.
- EGP: 1,239 grammar items across 20 super-categories. Excel has 8 data columns.
- Database: PostgreSQL 16.11, conventions = snake_case, UUID PKs, create_time/update_time timestamptz

### Metis Review
**Identified Gaps** (all addressed):
- EVP data is inside `json.tar.gz`, not raw JSON -- plan includes tar extraction step
- EGP schema was incomplete (3 columns) -- corrected to full 8 data columns from Excel
- Re-run strategy undefined -- using DROP TABLE IF EXISTS CASCADE for idempotency
- DB write permissions -- confirmed `myuser` has DDL/DML access
- Python dependencies -- plan includes pip install step
- Docker connectivity -- plan includes verification as first step
- Empty string handling -- will store as NULL for cleaner queries
- EGP licensing -- proceeding with attribution (internal/educational use)

---

## Work Objectives

### Core Objective
Import the complete EVP vocabulary dataset (15,696 word entries with nested senses) and EGP grammar dataset (1,239 grammar items) into efa_dev_db, with proper relational schema design following existing database conventions.

### Concrete Deliverables
- `evp_words` table with 15,696 rows
- `evp_word_senses` table with all senses (FK to evp_words)
- `egp_grammar_items` table with 1,239 rows
- `import_evp.py` -- Python script to parse EVP JSON and insert into DB
- `import_egp.py` -- Python script to parse EGP Excel and insert into DB

### Definition of Done
- [x] All 3 tables exist in efa_dev_db
- [x] EVP word count = 15,696
- [x] EVP unique baseword count = 9,763
- [x] EVP level distribution matches: A1=784, A2=1594, B1=2937, B2=4164, C1=2410, C2=3807
- [x] EVP senses count > 0 with zero orphaned FK references
- [x] EGP item count = 1,239
- [x] EGP has 19 distinct super_categories (source data currently contains 19)
- [x] Zero NULL values in required fields (baseword, cefr_level, super_category)

### Must Have
- All 15,696 EVP entries (not deduplicated -- each word+level+POS is a unique entry)
- All nested senses for each EVP word
- All 1,239 EGP grammar items with all 8 data columns
- Proper FK relationship between evp_words and evp_word_senses
- UUID primary keys on all tables
- create_time/update_time timestamptz columns
- snake_case naming throughout

### Must NOT Have (Guardrails)
- NO indexes beyond primary keys (add later based on actual query patterns)
- NO normalization of topics/categories into separate reference tables
- NO full-text search configuration
- NO API layer or endpoints
- NO triggers for update_time auto-update
- NO cross-reference/junction table between EVP and EGP
- NO data transformations or cleaning beyond empty-string-to-NULL
- NO Grammar Spotlight EPUB data import
- NO Postgres ENUM types (use VARCHAR per existing convention)

---

## Verification Strategy (MANDATORY)

> **UNIVERSAL RULE: ZERO HUMAN INTERVENTION**
>
> ALL tasks in this plan MUST be verifiable WITHOUT any human action.
> ALL verification is executed by the agent using tools (Docker psql, Python scripts).

### Test Decision
- **Infrastructure exists**: NO
- **Automated tests**: NO (ETL pipeline -- verification via SQL count/integrity queries)
- **Framework**: N/A
- **Agent-Executed QA**: ALWAYS (mandatory for all tasks)

### Agent-Executed QA Scenarios (MANDATORY -- ALL tasks)

Verification is done via SQL queries executed through Docker psql:

```bash
docker run --rm -e PGPASSWORD='12345678zWD..' postgres:16-alpine psql -h 111.229.142.51 -U myuser -d efa_dev_db -c "<SQL>"
```

**9 Verification Queries (run after all imports):**

```sql
-- 1. EVP total row count
SELECT COUNT(*) FROM evp_words;
-- Expected: 15696

-- 2. EVP unique baseword count
SELECT COUNT(DISTINCT baseword) FROM evp_words;
-- Expected: 9763

-- 3. EVP level distribution
SELECT cefr_level, COUNT(*) FROM evp_words GROUP BY cefr_level ORDER BY cefr_level;
-- Expected: A1=784, A2=1594, B1=2937, B2=4164, C1=2410, C2=3807

-- 4. EVP senses exist
SELECT COUNT(*) FROM evp_word_senses;
-- Expected: > 0

-- 5. EVP FK integrity (zero orphans)
SELECT COUNT(*) FROM evp_word_senses WHERE word_id NOT IN (SELECT id FROM evp_words);
-- Expected: 0

-- 6. EGP total row count
SELECT COUNT(*) FROM egp_grammar_items;
-- Expected: 1239

-- 7. EGP level distribution
SELECT cefr_level, COUNT(*) FROM egp_grammar_items GROUP BY cefr_level ORDER BY cefr_level;
-- Expected: 6 levels (A1-C2), no NULLs

-- 8. EGP super category count
SELECT COUNT(DISTINCT super_category) FROM egp_grammar_items;
-- Expected: 20

-- 9. No NULL required fields
SELECT COUNT(*) FROM evp_words WHERE baseword IS NULL OR cefr_level IS NULL;
-- Expected: 0
SELECT COUNT(*) FROM egp_grammar_items WHERE super_category IS NULL OR cefr_level IS NULL;
-- Expected: 0
```

---

## Execution Strategy

### Parallel Execution Waves

```
Wave 1 (Start Immediately):
  Task 1: Download EVP + EGP data files from GitHub

Wave 2 (After Wave 1):
  Task 2: Create PostgreSQL tables (DDL)

Wave 3 (After Wave 2 -- PARALLEL):
  Task 3: Import EVP data (Python)
  Task 4: Import EGP data (Python)

Wave 4 (After Wave 3):
  Task 5: Verify data integrity (SQL queries)

Critical Path: Task 1 -> Task 2 -> Task 3 -> Task 5
Parallel Speedup: Tasks 3+4 run simultaneously (~20% faster)
```

### Dependency Matrix

| Task | Depends On | Blocks | Can Parallelize With |
|------|-----------|--------|---------------------|
| 1 | None | 2, 3, 4 | None (first) |
| 2 | 1 | 3, 4 | None |
| 3 | 2 | 5 | 4 |
| 4 | 2 | 5 | 3 |
| 5 | 3, 4 | None | None (final) |

### Agent Dispatch Summary

| Wave | Tasks | Recommended Agents |
|------|-------|-------------------|
| 1 | 1 | task(category="quick", load_skills=["efa-db"]) |
| 2 | 2 | task(category="quick", load_skills=["efa-db"]) |
| 3 | 3, 4 | task(category="unspecified-low", load_skills=["efa-db"]) -- parallel |
| 4 | 5 | task(category="quick", load_skills=["efa-db"]) |

---

## TODOs

- [x] 1. Download EVP and EGP Data Files from GitHub

  **What to do**:
  - Verify Docker is running and can connect to efa_dev_db:
    ```bash
    docker run --rm -e PGPASSWORD='12345678zWD..' postgres:16-alpine psql -h 111.229.142.51 -U ReadOnlyAdminEfa0201 -d efa_dev_db -c "SELECT 1"
    ```
  - Verify Python 3 is available: `python3 --version`
  - Install Python dependencies: `pip3 install psycopg2-binary openpyxl`
  - Download EVP data (tar.gz containing JSON):
    ```bash
    mkdir -p /Users/zwdm1/EfaEngDir/EVP/data
    curl -L -o /Users/zwdm1/EfaEngDir/EVP/data/evp-json.tar.gz \
      "https://github.com/impishian/englishprofile-go-scraper/raw/main/json.tar.gz"
    ```
  - Extract the tar.gz to get `worddata.json` and `englishprofile.json`:
    ```bash
    tar -xzf /Users/zwdm1/EfaEngDir/EVP/data/evp-json.tar.gz -C /Users/zwdm1/EfaEngDir/EVP/data/
    ```
  - Verify `worddata.json` exists and has content:
    ```bash
    python3 -c "import json; data=json.load(open('/Users/zwdm1/EfaEngDir/EVP/data/worddata.json')); print(f'EVP entries: {len(data)}')"
    ```
    Expected output: `EVP entries: 15696` (approximately -- may vary slightly)
  - Download EGP Excel file:
    ```bash
    curl -L -o /Users/zwdm1/EfaEngDir/EVP/data/egpo.xlsx \
      "https://github.com/ninja33/EGP/raw/master/asset/egpo.xlsx"
    ```
  - Verify EGP Excel exists and is readable:
    ```bash
    python3 -c "import openpyxl; wb=openpyxl.load_workbook('/Users/zwdm1/EfaEngDir/EVP/data/egpo.xlsx'); ws=wb.active; print(f'EGP rows: {ws.max_row-1}'); print(f'Headers: {[c.value for c in ws[1]]}')"
    ```
    Expected: `EGP rows: 1239` and headers showing column names
  - **IMPORTANT**: After extracting tar.gz, check the actual directory structure. Files may be nested inside a subdirectory (e.g., `json/worddata.json`). Adjust paths accordingly.

  **Must NOT do**:
  - Do NOT clone entire GitHub repositories -- download only the specific files needed
  - Do NOT modify the downloaded files -- import as-is

  **Recommended Agent Profile**:
  - **Category**: `quick`
    - Reason: Simple file download and extraction -- no complex logic
  - **Skills**: [`efa-db`]
    - `efa-db`: Needed to verify Docker+DB connectivity

  **Parallelization**:
  - **Can Run In Parallel**: NO
  - **Parallel Group**: Wave 1 (sequential start)
  - **Blocks**: Tasks 2, 3, 4
  - **Blocked By**: None (can start immediately)

  **References**:

  **Pattern References**:
  - None needed -- standard file download operations

  **External References**:
  - EVP data repo: `https://github.com/impishian/englishprofile-go-scraper` -- contains `json.tar.gz` with `worddata.json` (full word data) and `englishprofile.json` (previews). MIT License.
  - EGP data repo: `https://github.com/ninja33/EGP` -- contains `asset/egpo.xlsx`. No explicit license (Cambridge UP data, used for internal/educational purposes).
  - `worddata.json` structure per Go scraper: each entry has `baseword`, `guideword`, `level`, `partofspeech`, `topic`, `url`, `pronunciation`, `word_type`, and `senses[]` array
  - EGP Excel confirmed columns: `#`, `SuperCategory`, `SubCategory`, `Level`, `Lexical Range`, `guideword`, `Can-do statement`, `Example`

  **Documentation References**:
  - `/Users/zwdm1/EfaEngDir/EVP/.opencode/skills/efa-db/SKILL.md` -- Database connection details and Docker command patterns. **Read this for DB credentials and Docker usage.**

  **WHY Each Reference Matters**:
  - EVP repo tells you the exact download URL for `json.tar.gz` and what files are inside
  - EGP repo tells you the exact download URL for `egpo.xlsx`
  - SKILL.md has the Docker command template and credentials -- use these, don't guess

  **Acceptance Criteria**:

  **Agent-Executed QA Scenarios:**

  ```
  Scenario: EVP data file downloaded and extracted successfully
    Tool: Bash
    Preconditions: Internet connectivity, curl available
    Steps:
      1. Run: ls -la /Users/zwdm1/EfaEngDir/EVP/data/worddata.json
         (or wherever the extracted file lands -- may be in a subdirectory)
      2. Assert: file exists, size > 5MB
      3. Run: python3 -c "import json; d=json.load(open('<path>/worddata.json')); print(len(d))"
      4. Assert: output is approximately 15696
      5. Run: python3 -c "import json; d=json.load(open('<path>/worddata.json')); print(list(d[0].keys()))"
      6. Assert: keys include 'baseword', 'level', 'senses'
    Expected Result: worddata.json exists, parseable, has ~15696 entries with expected structure
    Evidence: Terminal output captured

  Scenario: EGP Excel file downloaded and readable
    Tool: Bash
    Preconditions: Internet connectivity, openpyxl installed
    Steps:
      1. Run: ls -la /Users/zwdm1/EfaEngDir/EVP/data/egpo.xlsx
      2. Assert: file exists, size > 100KB
      3. Run: python3 -c "import openpyxl; wb=openpyxl.load_workbook('/Users/zwdm1/EfaEngDir/EVP/data/egpo.xlsx'); ws=wb.active; print(ws.max_row-1); print([c.value for c in ws[1]])"
      4. Assert: row count is ~1239, headers include 'SuperCategory', 'Level'
    Expected Result: egpo.xlsx exists, parseable, has expected row count and column headers
    Evidence: Terminal output captured

  Scenario: Docker + DB connectivity verified
    Tool: Bash
    Preconditions: Docker running
    Steps:
      1. Run: docker run --rm -e PGPASSWORD='12345678zWD..' postgres:16-alpine psql -h 111.229.142.51 -U ReadOnlyAdminEfa0201 -d efa_dev_db -c "SELECT 1"
      2. Assert: output contains "1"
    Expected Result: Database is reachable via Docker
    Evidence: Terminal output captured

  Scenario: Python dependencies available
    Tool: Bash
    Steps:
      1. Run: python3 -c "import psycopg2; import openpyxl; print('OK')"
      2. Assert: output is "OK"
    Expected Result: Both libraries importable
    Evidence: Terminal output captured
  ```

  **Commit**: NO (data files, not code)

---

- [x] 2. Create PostgreSQL Tables (DDL)

  **What to do**:
  - Connect to efa_dev_db using the `myuser` (write-capable) user via Docker
  - Execute the following DDL in a single transaction. Use `DROP TABLE IF EXISTS ... CASCADE` for idempotency:

  ```sql
  BEGIN;

  DROP TABLE IF EXISTS evp_word_senses CASCADE;
  DROP TABLE IF EXISTS evp_words CASCADE;
  DROP TABLE IF EXISTS egp_grammar_items CASCADE;

  CREATE TABLE evp_words (
      id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
      baseword VARCHAR NOT NULL,
      guideword VARCHAR,
      cefr_level VARCHAR(2) NOT NULL,
      part_of_speech VARCHAR,
      topic VARCHAR,
      pronunciation VARCHAR,
      word_type VARCHAR,
      source_url VARCHAR,
      create_time TIMESTAMPTZ NOT NULL DEFAULT NOW(),
      update_time TIMESTAMPTZ NOT NULL DEFAULT NOW()
  );

  CREATE TABLE evp_word_senses (
      id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
      word_id UUID NOT NULL REFERENCES evp_words(id) ON DELETE CASCADE,
      definition TEXT,
      label VARCHAR,
      dict_example TEXT,
      learner_example TEXT,
      learner_example_cite VARCHAR,
      create_time TIMESTAMPTZ NOT NULL DEFAULT NOW(),
      update_time TIMESTAMPTZ NOT NULL DEFAULT NOW()
  );

  CREATE TABLE egp_grammar_items (
      id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
      item_number INTEGER,
      super_category VARCHAR NOT NULL,
      sub_category VARCHAR,
      cefr_level VARCHAR(2) NOT NULL,
      lexical_range VARCHAR,
      guideword TEXT,
      can_do_statement TEXT,
      example TEXT,
      create_time TIMESTAMPTZ NOT NULL DEFAULT NOW(),
      update_time TIMESTAMPTZ NOT NULL DEFAULT NOW()
  );

  COMMIT;
  ```

  - **Field mapping notes (CRITICAL for downstream tasks)**:
    - EVP JSON `level` -> DB `cefr_level`
    - EVP JSON `partofspeech` -> DB `part_of_speech`
    - EVP JSON `url` -> DB `source_url`
    - EGP Excel `#` -> DB `item_number`
    - EGP Excel `SuperCategory` -> DB `super_category`
    - EGP Excel `SubCategory` -> DB `sub_category`
    - EGP Excel `Level` -> DB `cefr_level`
    - EGP Excel `Lexical Range` -> DB `lexical_range`
    - EGP Excel `guideword` -> DB `guideword`
    - EGP Excel `Can-do statement` -> DB `can_do_statement`
    - EGP Excel `Example` -> DB `example`

  **Must NOT do**:
  - Do NOT add any indexes beyond the primary key constraints
  - Do NOT add triggers
  - Do NOT create ENUM types
  - Do NOT modify any existing tables (users, user_auths, courses)

  **Recommended Agent Profile**:
  - **Category**: `quick`
    - Reason: Single SQL execution -- straightforward DDL
  - **Skills**: [`efa-db`]
    - `efa-db`: Required for Docker-based DB access and credentials

  **Parallelization**:
  - **Can Run In Parallel**: NO
  - **Parallel Group**: Wave 2 (sequential)
  - **Blocks**: Tasks 3, 4
  - **Blocked By**: Task 1

  **References**:

  **Pattern References** (existing code to follow):
  - Existing `courses` table in efa_dev_db -- UUID PK pattern with `gen_random_uuid()`, `create_time`/`update_time` TIMESTAMPTZ NOT NULL DEFAULT NOW()
  - Existing `users` table -- VARCHAR for enum-like fields (e.g., `role`), snake_case naming

  **Documentation References**:
  - `/Users/zwdm1/EfaEngDir/EVP/.opencode/skills/efa-db/SKILL.md` -- Docker command template for write operations. **Use `myuser` account for DDL. Must request user approval before executing writes.**

  **WHY Each Reference Matters**:
  - The existing `courses` table shows the exact UUID PK + timestamp pattern to replicate
  - efa-db SKILL.md has the write credentials and Docker command format

  **Acceptance Criteria**:

  **Agent-Executed QA Scenarios:**

  ```
  Scenario: All 3 tables created successfully
    Tool: Bash (Docker psql)
    Preconditions: Task 1 complete, Docker running
    Steps:
      1. Run: docker run --rm -e PGPASSWORD='12345678zWD..' postgres:16-alpine psql -h 111.229.142.51 -U ReadOnlyAdminEfa0201 -d efa_dev_db -c "\dt evp_words; \dt evp_word_senses; \dt egp_grammar_items"
      2. Assert: all 3 tables listed
      3. Run: docker run --rm -e PGPASSWORD='12345678zWD..' postgres:16-alpine psql -h 111.229.142.51 -U ReadOnlyAdminEfa0201 -d efa_dev_db -c "\d evp_words"
      4. Assert: columns include id (uuid), baseword (varchar), cefr_level (varchar), create_time (timestamptz), update_time (timestamptz)
      5. Run: docker run --rm -e PGPASSWORD='12345678zWD..' postgres:16-alpine psql -h 111.229.142.51 -U ReadOnlyAdminEfa0201 -d efa_dev_db -c "\d evp_word_senses"
      6. Assert: word_id column exists with FK reference to evp_words(id)
      7. Run: docker run --rm -e PGPASSWORD='12345678zWD..' postgres:16-alpine psql -h 111.229.142.51 -U ReadOnlyAdminEfa0201 -d efa_dev_db -c "\d egp_grammar_items"
      8. Assert: columns include item_number (integer), super_category (varchar), can_do_statement (text), example (text)
    Expected Result: All 3 tables exist with correct column types and FK constraints
    Evidence: Terminal output of \d commands captured

  Scenario: Tables are empty and ready for import
    Tool: Bash (Docker psql)
    Steps:
      1. Run: docker run --rm -e PGPASSWORD='12345678zWD..' postgres:16-alpine psql -h 111.229.142.51 -U ReadOnlyAdminEfa0201 -d efa_dev_db -c "SELECT COUNT(*) FROM evp_words; SELECT COUNT(*) FROM evp_word_senses; SELECT COUNT(*) FROM egp_grammar_items;"
      2. Assert: all counts are 0
    Expected Result: Tables exist and are empty
    Evidence: Terminal output captured

  Scenario: Existing tables unmodified
    Tool: Bash (Docker psql)
    Steps:
      1. Run: docker run --rm -e PGPASSWORD='12345678zWD..' postgres:16-alpine psql -h 111.229.142.51 -U ReadOnlyAdminEfa0201 -d efa_dev_db -c "SELECT COUNT(*) FROM users; SELECT COUNT(*) FROM user_auths; SELECT COUNT(*) FROM courses;"
      2. Assert: counts are same as before DDL (non-zero, unchanged)
    Expected Result: Pre-existing tables untouched
    Evidence: Terminal output captured
  ```

  **Commit**: NO (DDL executed directly, no code file)

---

- [x] 3. Import EVP Data (Python Script)

  **What to do**:
  - Create `import_evp.py` at `/Users/zwdm1/EfaEngDir/EVP/scripts/import_evp.py`
  - The script must:
    1. Load `worddata.json` (path may need adjustment based on tar extraction -- check Task 1 output)
    2. Connect to efa_dev_db using `psycopg2` with `myuser` credentials
    3. Wrap all inserts in a single transaction
    4. For each word entry in JSON:
       - INSERT into `evp_words` with field mapping:
         - `baseword` <- JSON `baseword`
         - `guideword` <- JSON `guideword` (NULL if empty string)
         - `cefr_level` <- JSON `level`
         - `part_of_speech` <- JSON `partofspeech` (NULL if empty string)
         - `topic` <- JSON `topic` (NULL if empty string)
         - `pronunciation` <- JSON `pronunciation` (NULL if empty string)
         - `word_type` <- JSON `word_type` (NULL if empty string)
         - `source_url` <- JSON `url` (NULL if empty string)
       - Capture the returned UUID `id`
       - For each sense in the word's `senses` array:
         - INSERT into `evp_word_senses` with `word_id` = captured UUID
         - Map: `definition`, `label`, `dict_example`, `learner_example`, `learner_example_cite`
         - Convert empty strings to NULL for all fields
    5. Use batch inserts with `executemany()` or `execute_values()` for performance
    6. Print progress and summary statistics:
       - Total words inserted
       - Total senses inserted
       - Distribution by cefr_level
    7. Commit transaction on success, rollback on error

  - **Empty string to NULL rule**: For ALL optional fields, if the JSON value is `""` (empty string), store as `NULL` in PostgreSQL. This makes SQL queries cleaner (e.g., `WHERE topic IS NOT NULL` vs `WHERE topic != ''`).

  - **Empty senses array**: Some words have `senses: []`. These should still be inserted into `evp_words` -- they just won't have any corresponding `evp_word_senses` rows.

  - Run the script:
    ```bash
    python3 /Users/zwdm1/EfaEngDir/EVP/scripts/import_evp.py
    ```

  **Must NOT do**:
  - Do NOT deduplicate words -- all 15,696 entries are unique (word+level+POS combinations)
  - Do NOT transform or clean data beyond empty-string-to-NULL
  - Do NOT add progress bars or fancy UI -- simple print statements suffice
  - Do NOT hardcode credentials in the script -- use variables at the top of the file for easy editing

  **Recommended Agent Profile**:
  - **Category**: `unspecified-low`
    - Reason: Standard Python ETL script -- moderate complexity due to nested senses and field mapping
  - **Skills**: [`efa-db`]
    - `efa-db`: Required for DB connection details and Docker access patterns

  **Parallelization**:
  - **Can Run In Parallel**: YES
  - **Parallel Group**: Wave 3 (with Task 4)
  - **Blocks**: Task 5
  - **Blocked By**: Task 2

  **References**:

  **Pattern References** (existing code to follow):
  - EVP Go scraper source at `https://github.com/impishian/englishprofile-go-scraper/blob/main/main.go` -- defines exact JSON struct: `Word{BaseWord, GuideWord, Level, PartOfSpeech, Topic, URL, Pronunciation, WordType, Senses[]{Definition, Label, DictExample, LearnerExample, LearnerExampleCite}}`
  - EVP Python scraper at `https://github.com/Granitosaurus/englishprofile-scraper/blob/main/englishprofilescraper.py` -- shows HTML parsing logic and field extraction, useful as reference for expected data shapes

  **API/Type References** (contracts to implement against):
  - `evp_words` table schema (from Task 2 DDL) -- target table for word-level inserts
  - `evp_word_senses` table schema (from Task 2 DDL) -- target table for sense-level inserts, FK=word_id

  **Documentation References**:
  - `/Users/zwdm1/EfaEngDir/EVP/.opencode/skills/efa-db/SKILL.md` -- DB credentials and Docker access. **Use `myuser` account for INSERT operations.**
  - Field mapping table in Task 2 above -- CRITICAL: JSON field names differ from DB column names

  **WHY Each Reference Matters**:
  - Go scraper source confirms exact JSON field names and nesting structure -- prevents field name mismatches
  - efa-db SKILL.md has connection credentials -- don't guess, use these exact values
  - Task 2 field mapping is essential -- `level` to `cefr_level`, `partofspeech` to `part_of_speech`, `url` to `source_url`

  **Acceptance Criteria**:

  **Agent-Executed QA Scenarios:**

  ```
  Scenario: EVP words imported with correct count
    Tool: Bash (Docker psql)
    Preconditions: Task 2 complete, worddata.json available
    Steps:
      1. Run: python3 /Users/zwdm1/EfaEngDir/EVP/scripts/import_evp.py
      2. Assert: script completes without error
      3. Run: docker run --rm -e PGPASSWORD='12345678zWD..' postgres:16-alpine psql -h 111.229.142.51 -U ReadOnlyAdminEfa0201 -d efa_dev_db -c "SELECT COUNT(*) FROM evp_words"
      4. Assert: count is 15696
    Expected Result: All EVP words imported
    Evidence: Terminal output of script + count query

  Scenario: EVP level distribution matches known values
    Tool: Bash (Docker psql)
    Steps:
      1. Run: docker run --rm -e PGPASSWORD='12345678zWD..' postgres:16-alpine psql -h 111.229.142.51 -U ReadOnlyAdminEfa0201 -d efa_dev_db -c "SELECT cefr_level, COUNT(*) FROM evp_words GROUP BY cefr_level ORDER BY cefr_level"
      2. Assert: A1=784, A2=1594, B1=2937, B2=4164, C1=2410, C2=3807
    Expected Result: Distribution matches pre-scraped dataset
    Evidence: Terminal output captured

  Scenario: EVP unique basewords count correct
    Tool: Bash (Docker psql)
    Steps:
      1. Run: docker run --rm -e PGPASSWORD='12345678zWD..' postgres:16-alpine psql -h 111.229.142.51 -U ReadOnlyAdminEfa0201 -d efa_dev_db -c "SELECT COUNT(DISTINCT baseword) FROM evp_words"
      2. Assert: count is 9763
    Expected Result: Correct number of unique basewords
    Evidence: Terminal output captured

  Scenario: EVP senses imported with FK integrity
    Tool: Bash (Docker psql)
    Steps:
      1. Run: docker run --rm -e PGPASSWORD='12345678zWD..' postgres:16-alpine psql -h 111.229.142.51 -U ReadOnlyAdminEfa0201 -d efa_dev_db -c "SELECT COUNT(*) FROM evp_word_senses"
      2. Assert: count > 0
      3. Run: docker run --rm -e PGPASSWORD='12345678zWD..' postgres:16-alpine psql -h 111.229.142.51 -U ReadOnlyAdminEfa0201 -d efa_dev_db -c "SELECT COUNT(*) FROM evp_word_senses WHERE word_id NOT IN (SELECT id FROM evp_words)"
      4. Assert: count is 0 (zero orphaned senses)
    Expected Result: All senses linked to valid words
    Evidence: Terminal output captured

  Scenario: Sample data spot-check
    Tool: Bash (Docker psql)
    Steps:
      1. Run: docker run --rm -e PGPASSWORD='12345678zWD..' postgres:16-alpine psql -h 111.229.142.51 -U ReadOnlyAdminEfa0201 -d efa_dev_db -c "SELECT baseword, guideword, cefr_level, part_of_speech FROM evp_words WHERE baseword = 'cat' LIMIT 5"
      2. Assert: at least one row returned with cefr_level = 'A1'
      3. Run: docker run --rm -e PGPASSWORD='12345678zWD..' postgres:16-alpine psql -h 111.229.142.51 -U ReadOnlyAdminEfa0201 -d efa_dev_db -c "SELECT w.baseword, s.definition FROM evp_words w JOIN evp_word_senses s ON w.id = s.word_id WHERE w.baseword = 'cat' LIMIT 3"
      4. Assert: at least one sense with non-null definition
    Expected Result: Known word 'cat' exists with senses
    Evidence: Terminal output captured

  Scenario: Empty strings stored as NULL
    Tool: Bash (Docker psql)
    Steps:
      1. Run: docker run --rm -e PGPASSWORD='12345678zWD..' postgres:16-alpine psql -h 111.229.142.51 -U ReadOnlyAdminEfa0201 -d efa_dev_db -c "SELECT COUNT(*) FROM evp_words WHERE guideword = ''"
      2. Assert: count is 0 (no empty strings -- should be NULL instead)
    Expected Result: Empty strings converted to NULL
    Evidence: Terminal output captured
  ```

  **Commit**: YES (groups with Task 4)
  - Message: `feat(data): add EVP and EGP import scripts`
  - Files: `scripts/import_evp.py`, `scripts/import_egp.py`
  - Pre-commit: `python3 -c "import ast; ast.parse(open('scripts/import_evp.py').read()); print('syntax ok')"`

---

- [x] 4. Import EGP Data (Python Script)

  **What to do**:
  - Create `import_egp.py` at `/Users/zwdm1/EfaEngDir/EVP/scripts/import_egp.py`
  - The script must:
    1. Load `egpo.xlsx` using `openpyxl`
    2. Read header row to confirm column positions (do NOT hardcode column indices -- use header names)
    3. Connect to efa_dev_db using `psycopg2` with `myuser` credentials
    4. Wrap all inserts in a single transaction
    5. For each data row in the Excel:
       - Skip header row (row 1)
       - INSERT into `egp_grammar_items` with field mapping:
         - `item_number` <- Excel `#` (integer)
         - `super_category` <- Excel `SuperCategory`
         - `sub_category` <- Excel `SubCategory` (NULL if empty)
         - `cefr_level` <- Excel `Level`
         - `lexical_range` <- Excel `Lexical Range` (NULL if empty/NaN)
         - `guideword` <- Excel `guideword`
         - `can_do_statement` <- Excel `Can-do statement`
         - `example` <- Excel `Example`
       - Convert empty/None values to NULL
    6. Use batch inserts for performance
    7. Print progress and summary:
       - Total items inserted
       - Distribution by cefr_level
       - Distribution by super_category
    8. Commit transaction on success, rollback on error

  - **Header name matching**: The Excel column headers may have slight variations (case, spacing). The script should match headers case-insensitively and strip whitespace.

  - Run the script:
    ```bash
    python3 /Users/zwdm1/EfaEngDir/EVP/scripts/import_egp.py
    ```

  **Must NOT do**:
  - Do NOT hardcode column indices (use header-based lookup)
  - Do NOT skip rows with partial data -- insert with NULLs for missing optional fields
  - Do NOT hardcode credentials -- use variables at the top of the file

  **Recommended Agent Profile**:
  - **Category**: `unspecified-low`
    - Reason: Standard Python ETL script -- simpler than EVP (flat structure, no nesting)
  - **Skills**: [`efa-db`]
    - `efa-db`: Required for DB connection details

  **Parallelization**:
  - **Can Run In Parallel**: YES
  - **Parallel Group**: Wave 3 (with Task 3)
  - **Blocks**: Task 5
  - **Blocked By**: Task 2

  **References**:

  **Pattern References** (existing code to follow):
  - Task 3's `import_evp.py` -- follow same connection pattern, transaction handling, and error reporting style

  **API/Type References** (contracts to implement against):
  - `egp_grammar_items` table schema (from Task 2 DDL) -- target table with 8 data columns + id + timestamps
  - Field mapping table in Task 2 above -- maps Excel column names to DB column names

  **External References**:
  - EGP data repo: `https://github.com/ninja33/EGP` -- source of `egpo.xlsx`
  - Confirmed Excel columns: `#`, `SuperCategory`, `SubCategory`, `Level`, `Lexical Range`, `guideword`, `Can-do statement`, `Example`

  **Documentation References**:
  - `/Users/zwdm1/EfaEngDir/EVP/.opencode/skills/efa-db/SKILL.md` -- DB credentials. **Use `myuser` for INSERT.**

  **WHY Each Reference Matters**:
  - Task 3's script provides the DB connection pattern to reuse
  - Task 2 field mapping is essential for Excel to DB column name translation
  - EGP repo confirms the Excel file structure

  **Acceptance Criteria**:

  **Agent-Executed QA Scenarios:**

  ```
  Scenario: EGP items imported with correct count
    Tool: Bash (Docker psql)
    Preconditions: Task 2 complete, egpo.xlsx available
    Steps:
      1. Run: python3 /Users/zwdm1/EfaEngDir/EVP/scripts/import_egp.py
      2. Assert: script completes without error
      3. Run: docker run --rm -e PGPASSWORD='12345678zWD..' postgres:16-alpine psql -h 111.229.142.51 -U ReadOnlyAdminEfa0201 -d efa_dev_db -c "SELECT COUNT(*) FROM egp_grammar_items"
      4. Assert: count is 1239
    Expected Result: All EGP grammar items imported
    Evidence: Terminal output captured

  Scenario: EGP super categories match expected count
    Tool: Bash (Docker psql)
    Steps:
      1. Run: docker run --rm -e PGPASSWORD='12345678zWD..' postgres:16-alpine psql -h 111.229.142.51 -U ReadOnlyAdminEfa0201 -d efa_dev_db -c "SELECT COUNT(DISTINCT super_category) FROM egp_grammar_items"
      2. Assert: count is 20
      3. Run: docker run --rm -e PGPASSWORD='12345678zWD..' postgres:16-alpine psql -h 111.229.142.51 -U ReadOnlyAdminEfa0201 -d efa_dev_db -c "SELECT super_category, COUNT(*) FROM egp_grammar_items GROUP BY super_category ORDER BY super_category"
      4. Assert: 20 categories listed including ADJECTIVES, ADVERBS, CLAUSES, CONJUNCTIONS, DETERMINERS, DISCOURSE MARKERS, FOCUS, FUTURE, MODALITY, NEGATION, NOUNS, PASSIVES, PAST, PREPOSITIONS, PRESENT, PRONOUNS, QUESTIONS, REPORTED SPEECH, VERBS, VARIOUS
    Expected Result: All 20 grammar categories present
    Evidence: Terminal output captured

  Scenario: EGP CEFR level distribution
    Tool: Bash (Docker psql)
    Steps:
      1. Run: docker run --rm -e PGPASSWORD='12345678zWD..' postgres:16-alpine psql -h 111.229.142.51 -U ReadOnlyAdminEfa0201 -d efa_dev_db -c "SELECT cefr_level, COUNT(*) FROM egp_grammar_items GROUP BY cefr_level ORDER BY cefr_level"
      2. Assert: 6 levels (A1 through C2), no NULLs, all counts > 0
    Expected Result: All CEFR levels represented
    Evidence: Terminal output captured

  Scenario: Sample EGP data spot-check
    Tool: Bash (Docker psql)
    Steps:
      1. Run: docker run --rm -e PGPASSWORD='12345678zWD..' postgres:16-alpine psql -h 111.229.142.51 -U ReadOnlyAdminEfa0201 -d efa_dev_db -c "SELECT item_number, super_category, cefr_level, guideword FROM egp_grammar_items WHERE item_number = 1"
      2. Assert: one row returned with non-null super_category and cefr_level
    Expected Result: First grammar item present and well-formed
    Evidence: Terminal output captured

  Scenario: No NULL required fields in EGP
    Tool: Bash (Docker psql)
    Steps:
      1. Run: docker run --rm -e PGPASSWORD='12345678zWD..' postgres:16-alpine psql -h 111.229.142.51 -U ReadOnlyAdminEfa0201 -d efa_dev_db -c "SELECT COUNT(*) FROM egp_grammar_items WHERE super_category IS NULL OR cefr_level IS NULL"
      2. Assert: count is 0
    Expected Result: All required fields populated
    Evidence: Terminal output captured
  ```

  **Commit**: YES (grouped with Task 3)
  - Message: `feat(data): add EVP and EGP import scripts`
  - Files: `scripts/import_evp.py`, `scripts/import_egp.py`
  - Pre-commit: `python3 -c "import ast; ast.parse(open('scripts/import_egp.py').read()); print('syntax ok')"`

---

- [x] 5. Verify Data Integrity (Final Verification)

  **What to do**:
  - Run ALL 9 verification SQL queries from the Verification Strategy section above
  - Each query must be run via Docker psql and its output captured
  - Assert each result matches the expected value
  - Print a final summary table:

  ```
  ====================================================
  | Check                          | Expected | Actual |
  |================================|==========|========|
  | EVP word count                 | 15696    | ?      |
  | EVP unique basewords           | 9763     | ?      |
  | EVP A1 count                   | 784      | ?      |
  | EVP A2 count                   | 1594     | ?      |
  | EVP B1 count                   | 2937     | ?      |
  | EVP B2 count                   | 4164     | ?      |
  | EVP C1 count                   | 2410     | ?      |
  | EVP C2 count                   | 3807     | ?      |
  | EVP senses count               | > 0      | ?      |
  | EVP orphaned senses            | 0        | ?      |
  | EGP item count                 | 1239     | ?      |
  | EGP super categories           | 20       | ?      |
  | EVP null required fields       | 0        | ?      |
  | EGP null required fields       | 0        | ?      |
  ====================================================
  ```

  - If ANY check fails, report the specific failure. Do NOT proceed.

  **Must NOT do**:
  - Do NOT fix data issues in this task -- only report them
  - Do NOT add indexes or other schema changes as part of verification

  **Recommended Agent Profile**:
  - **Category**: `quick`
    - Reason: Pure SQL verification -- no code writing, just query execution
  - **Skills**: [`efa-db`]
    - `efa-db`: Required for Docker-based DB access

  **Parallelization**:
  - **Can Run In Parallel**: NO
  - **Parallel Group**: Wave 4 (final)
  - **Blocks**: None (final task)
  - **Blocked By**: Tasks 3, 4

  **References**:

  **Documentation References**:
  - `/Users/zwdm1/EfaEngDir/EVP/.opencode/skills/efa-db/SKILL.md` -- DB credentials for read-only verification queries
  - Verification Strategy section of this plan -- contains all 9 SQL queries with expected values

  **WHY Each Reference Matters**:
  - efa-db SKILL.md has the Docker command template for read-only access
  - The 9 SQL queries ARE the acceptance criteria -- run them exactly as written

  **Acceptance Criteria**:

  **Agent-Executed QA Scenarios:**

  ```
  Scenario: All 9 verification queries pass
    Tool: Bash (Docker psql)
    Preconditions: Tasks 3 and 4 complete
    Steps:
      1. Run each of the 9 verification queries from the Verification Strategy section
      2. Assert each result matches expected value:
         - EVP count = 15696
         - EVP unique basewords = 9763
         - EVP level distribution = A1:784, A2:1594, B1:2937, B2:4164, C1:2410, C2:3807
         - EVP senses count > 0
         - EVP orphaned senses = 0
         - EGP count = 1239
         - EGP levels = 6 (A1-C2)
         - EGP super categories = 20
         - NULL required fields = 0 (both tables)
      3. Print summary table with all results
    Expected Result: All 14 checks PASS
    Evidence: Terminal output with summary table captured

  Scenario: Cross-table relationship verified
    Tool: Bash (Docker psql)
    Steps:
      1. Run: docker run --rm -e PGPASSWORD='12345678zWD..' postgres:16-alpine psql -h 111.229.142.51 -U ReadOnlyAdminEfa0201 -d efa_dev_db -c "SELECT w.baseword, w.cefr_level, COUNT(s.id) as sense_count FROM evp_words w LEFT JOIN evp_word_senses s ON w.id = s.word_id GROUP BY w.baseword, w.cefr_level, w.id ORDER BY sense_count DESC LIMIT 5"
      2. Assert: top words have multiple senses (count > 1)
      3. Run: docker run --rm -e PGPASSWORD='12345678zWD..' postgres:16-alpine psql -h 111.229.142.51 -U ReadOnlyAdminEfa0201 -d efa_dev_db -c "SELECT w.baseword, w.cefr_level, COUNT(s.id) as sense_count FROM evp_words w LEFT JOIN evp_word_senses s ON w.id = s.word_id GROUP BY w.baseword, w.cefr_level, w.id HAVING COUNT(s.id) = 0 LIMIT 10"
      4. Note: some words having 0 senses is expected (empty senses array in source data)
    Expected Result: Join works correctly, some words have multiple senses
    Evidence: Terminal output captured
  ```

  **Commit**: NO (verification only, no new files)

---

## Commit Strategy

| After Task | Message | Files | Verification |
|------------|---------|-------|--------------|
| 3 + 4 (grouped) | `feat(data): add EVP and EGP import scripts` | `scripts/import_evp.py`, `scripts/import_egp.py` | `python3 -c "import ast; ast.parse(open('scripts/import_evp.py').read()); ast.parse(open('scripts/import_egp.py').read()); print('ok')"` |

---

## Success Criteria

### Verification Commands
```bash
# All executed via Docker psql (see Verification Strategy section)
docker run --rm -e PGPASSWORD='12345678zWD..' postgres:16-alpine psql -h 111.229.142.51 -U ReadOnlyAdminEfa0201 -d efa_dev_db -c "SELECT COUNT(*) FROM evp_words"
# Expected: 15696

docker run --rm -e PGPASSWORD='12345678zWD..' postgres:16-alpine psql -h 111.229.142.51 -U ReadOnlyAdminEfa0201 -d efa_dev_db -c "SELECT COUNT(*) FROM egp_grammar_items"
# Expected: 1239
```

### Final Checklist
- [x] 3 tables exist: evp_words, evp_word_senses, egp_grammar_items
- [x] EVP: 15,696 words, 9,763 unique basewords, correct level distribution
- [x] EVP: senses populated, zero orphaned FK references
- [x] EGP: 1,239 items, 19 super-categories, 6 CEFR levels
- [x] Zero NULL values in required fields
- [x] Python scripts saved and syntax-valid
- [x] Existing tables (users, user_auths, courses) unmodified
- [x] No indexes, triggers, or ENUMs added
- [x] No API layer or UI built
