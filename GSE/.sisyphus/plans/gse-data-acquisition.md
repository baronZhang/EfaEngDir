# GSE Data Acquisition & Database Storage

## TL;DR

> **Quick Summary**: Scrape all GSE (Global Scale of English) data from Pearson's GSE Teacher Toolkit using a hybrid approach — direct API calls for Vocabulary (~41K items), and Playwright browser export for Learning Objectives and Grammar (descriptors API has server-side bugs). Store all data in new PostgreSQL tables in `efa_dev_db` following existing EVP/EGP schema patterns.
> 
> **Deliverables**:
> - Python/TypeScript scraping scripts for all 3 GSE datasets (Learning Objectives, Grammar, Vocabulary)
> - 3 new PostgreSQL tables: `gse_learning_objectives`, `gse_grammar`, `gse_vocabulary`
> - Data for all 5 audience types: Adult General, Academic, Professional, Young Learners, Pre-primary
> - Verification via SQL row counts and data integrity checks
> 
> **Estimated Effort**: Medium
> **Parallel Execution**: YES - 2 waves (API recon → data extraction/DB creation → insertion/verification)
> **Critical Path**: Task 1 (API Recon) → Task 2/3/4 (parallel extraction + DB) → Task 5/6/7 (insertion) → Task 8 (verification)

---

## Context

### Original Request
Scrape all GSE data from Pearson's GSE Teacher Toolkit website and store it in new PostgreSQL tables in `efa_dev_db`, following the existing schema patterns used for EVP/EGP data.

### Interview Summary
**Key Discussions**:
- **Datasets**: ALL 3 — Learning Objectives (Can-Do statements), Grammar, Vocabulary
- **Audience types**: ALL 5 — Adult General, Academic, Professional, Young Learners, Pre-primary
- **Scraping approach**: Playwright browser automation (user's choice), now updated to hybrid API+Playwright based on Metis findings
- **Test strategy**: No automated unit tests — Agent-Executed QA via SQL queries
- **Table design**: Follow existing patterns (uuid PKs, snake_case, timestamps)

**Research Findings**:
- GSE Toolkit is an AngularJS 1.x SPA at `https://english.com/gse/teacher-toolkit/user/lo`
- Uses DataTables v1.10.21, jQuery, client-side export (pdfmake, download.js)
- No authentication required for basic access
- Cookie banner must be dismissed before interaction
- `window.statefulSearch = true` — search state reflected in URL
- Existing DB tables: `evp_words`, `evp_word_senses`, `egp_grammar_items`
- DB conventions: uuid PKs via `gen_random_uuid()`, snake_case, `create_time`/`update_time` with timezone

### Metis Review
**Critical Findings** (addressed):
1. **Internal API endpoints discovered** — The toolkit has backend APIs that can be called directly via HTTP, no Playwright needed for some datasets
2. **Vocabulary API works** (`/api/v1/vocabulary`) — supports pagination up to 10,000 items/page, 41,402 total items, ~5 requests to get all data
3. **Descriptors API is broken** (`/api/v1/descriptors/search`) — returns 500 errors due to backend ElasticSearch bug. Learning Objectives and Grammar go through this endpoint
4. **Hybrid strategy needed**: Vocabulary via direct API calls; Learning Objectives + Grammar via Playwright browser export (Excel/CSV) as fallback
5. **Audience filtering** available via API query params for vocabulary; via UI filters for descriptors

**Identified Gaps** (addressed):
- Cookie banner dismissal must be handled before any Playwright interaction
- The descriptors `/search` endpoint may work with specific query parameters (needs investigation in Task 1)
- Rate limiting behavior unknown for the API — add delays between requests as precaution
- Export file format/structure not yet confirmed — Task 1 will map exact fields

---

## Work Objectives

### Core Objective
Acquire ALL GSE data (Learning Objectives, Grammar, Vocabulary) for all 5 audience types from Pearson's GSE Teacher Toolkit and store it in properly structured PostgreSQL tables in `efa_dev_db`.

### Concrete Deliverables
- Script(s) that fetch GSE Vocabulary via direct API calls
- Script(s) that export GSE Learning Objectives and Grammar via Playwright browser automation
- SQL DDL for 3 new tables: `gse_learning_objectives`, `gse_grammar`, `gse_vocabulary`
- All data inserted into `efa_dev_db`
- Verification report showing row counts and data completeness

### Definition of Done
- [x] All 3 GSE tables exist in `efa_dev_db` with data
- [x] Vocabulary table has ~41,000+ rows covering all audience types
- [x] Learning Objectives table has data for all 5 audience types × 4 skills
- [x] Grammar table has data for all applicable audience types
- [x] No NULL values in critical fields (gse_level, cefr_level, descriptor/word)
- [x] GSE levels properly mapped to CEFR levels

### Must Have
- All 3 datasets (Learning Objectives, Grammar, Vocabulary) fully captured
- All 5 audience types represented in each applicable dataset
- UUID primary keys via `gen_random_uuid()`
- `create_time` and `update_time` timestamp columns with timezone
- `source_url` column tracking the source of each record
- `audience_type` column to distinguish data by audience (Adult General, Academic, etc.)
- GSE numeric level (10-90) and CEFR level (A1-C2) both stored

### Must NOT Have (Guardrails)
- DO NOT modify existing EVP/EGP tables
- DO NOT create application-level APIs, endpoints, or UI
- DO NOT over-engineer the scraping — simple scripts, not a reusable framework
- DO NOT add unnecessary indexes or constraints beyond PKs and FKs
- DO NOT store duplicate records — deduplicate before insertion
- DO NOT hardcode database credentials in scripts — use environment variables or the efa-db skill connection pattern
- DO NOT make more than 10,000 requests — use pagination efficiently
- DO NOT skip error handling for network requests — retry with backoff on failures

---

## Verification Strategy (MANDATORY)

> **UNIVERSAL RULE: ZERO HUMAN INTERVENTION**
>
> ALL tasks in this plan MUST be verifiable WITHOUT any human action.
> This is NOT conditional — it applies to EVERY task, regardless of test strategy.

### Test Decision
- **Infrastructure exists**: NO (no test framework set up)
- **Automated tests**: NO (user chose Agent-Executed QA)
- **Framework**: None
- **Agent-Executed QA**: ALWAYS — SQL queries, API response validation, row count checks

### Agent-Executed QA Scenarios (MANDATORY — ALL tasks)

**Verification Tool by Deliverable Type:**

| Type | Tool | How Agent Verifies |
|------|------|-------------------|
| API data fetching | Bash (curl/httpie) | Send requests, parse JSON responses, validate structure |
| Playwright export | Playwright (playwright skill) | Navigate, interact, export, verify file downloaded |
| Database tables | Bash (efa-db skill / psql via Docker) | Run SQL DDL, verify table exists, check schema |
| Data insertion | Bash (efa-db skill / psql via Docker) | Run COUNT(*), check for NULLs, verify audience coverage |

---

## Execution Strategy

### Parallel Execution Waves

```
Wave 1 (Start Immediately):
├── Task 1: API Recon & Endpoint Mapping (must run first - all other tasks depend on findings)

Wave 2 (After Task 1):
├── Task 2: Fetch Vocabulary via API (independent)
├── Task 3: Export Learning Objectives via Playwright (independent)  
├── Task 4: Export Grammar via Playwright (independent)
└── Task 5: Create PostgreSQL Tables (independent of data fetching)

Wave 3 (After Wave 2):
├── Task 6: Parse & Insert Vocabulary Data (depends: 2, 5)
├── Task 7: Parse & Insert Learning Objectives Data (depends: 3, 5)
└── Task 8: Parse & Insert Grammar Data (depends: 4, 5)

Wave 4 (After Wave 3):
└── Task 9: Full Data Verification & Integrity Checks (depends: 6, 7, 8)

Critical Path: Task 1 → Task 2 → Task 6 → Task 9
Parallel Speedup: ~50% faster than sequential (Wave 2 is 4 tasks in parallel)
```

### Dependency Matrix

| Task | Depends On | Blocks | Can Parallelize With |
|------|------------|--------|---------------------|
| 1 | None | 2, 3, 4, 5 | None (must run first) |
| 2 | 1 | 6 | 3, 4, 5 |
| 3 | 1 | 7 | 2, 4, 5 |
| 4 | 1 | 8 | 2, 3, 5 |
| 5 | 1 | 6, 7, 8 | 2, 3, 4 |
| 6 | 2, 5 | 9 | 7, 8 |
| 7 | 3, 5 | 9 | 6, 8 |
| 8 | 4, 5 | 9 | 6, 7 |
| 9 | 6, 7, 8 | None | None (final) |

### Agent Dispatch Summary

| Wave | Tasks | Recommended Agents |
|------|-------|-------------------|
| 1 | 1 | task(category="deep", load_skills=["playwright", "efa-db"], run_in_background=false) |
| 2 | 2, 3, 4, 5 | dispatch 4 tasks in parallel: 2 (unspecified-high), 3+4 (playwright), 5 (efa-db) |
| 3 | 6, 7, 8 | dispatch 3 tasks in parallel: all use efa-db skill |
| 4 | 9 | task(category="quick", load_skills=["efa-db"], run_in_background=false) |

---

## TODOs

- [x] 1. API Recon & Endpoint Mapping

  **What to do**:
  - Fetch and analyze `https://english.com/gse/teacher-toolkit/user/main.js` (webpack bundle) to extract all API endpoint patterns
  - Test the Vocabulary API endpoint: `GET https://english.com/gse/teacher-toolkit/api/v1/vocabulary?page=1&pageSize=10` — confirm response structure, available query params (audience, GSE range, etc.)
  - Test the Descriptors API endpoint: `POST https://english.com/gse/teacher-toolkit/api/v1/descriptors/search` — test with various query parameter combinations to determine if the 500 error can be worked around
  - If descriptors API works with certain params: document the working request format for each audience type
  - If descriptors API remains broken: confirm Playwright export strategy — navigate to toolkit, apply filters, export to Excel/CSV, document the exact UI flow
  - Use Playwright to load the toolkit page, dismiss cookie banner, and intercept network requests to see what API calls the frontend makes when loading data
  - Document ALL discovered endpoints with their request/response schemas
  - Map the exact field names returned by each API/export to the planned database columns
  - Test pagination limits — confirm max `pageSize` accepted (known: up to 10,000 for vocabulary)
  - Check if API has rate limiting — make 5 rapid requests and observe behavior
  - Identify audience type parameter values (e.g., `audience=adult`, `audience=young_learners`, etc.)

  **Must NOT do**:
  - Do NOT start bulk data fetching — this task is ONLY for reconnaissance
  - Do NOT create database tables yet
  - Do NOT write permanent scraping scripts — this is exploratory

  **Recommended Agent Profile**:
  - **Category**: `deep`
    - Reason: This is an investigation task requiring deep analysis of a webpack bundle, API testing, and network interception — needs autonomous problem-solving
  - **Skills**: [`playwright`, `efa-db`]
    - `playwright`: Need browser automation to intercept network requests, dismiss cookie banner, observe frontend API calls
    - `efa-db`: Need DB access to understand existing schema patterns for field mapping
  - **Skills Evaluated but Omitted**:
    - `xlsx`: Not needed yet — no file parsing in this task

  **Parallelization**:
  - **Can Run In Parallel**: NO
  - **Parallel Group**: Wave 1 (solo)
  - **Blocks**: Tasks 2, 3, 4, 5 (all subsequent tasks depend on findings)
  - **Blocked By**: None (can start immediately)

  **References** (CRITICAL):

  **Pattern References**:
  - GSE Toolkit HTML source saved at: `/Users/zwdm1/.local/share/opencode/tool-output/tool_c3c63b4d1001HsvhkUbuB1LMdd` — contains the full page HTML with AngularJS app structure, script references, and DataTables config

  **API/Type References**:
  - Known vocabulary endpoint: `GET /gse/teacher-toolkit/api/v1/vocabulary?page=1&pageSize=10`
  - Known descriptors endpoint: `POST /gse/teacher-toolkit/api/v1/descriptors/search` (currently returning 500)
  - Base URL: `https://english.com`
  - `window.basePath = '/gse/teacher-toolkit/user/'` (found in HTML source)

  **Documentation References**:
  - GSE-CEFR mapping: 10-29=A1, 30-42=A2, 43-58=B1, 59-75=B2, 76-84=C1, 85-90=C2
  - 5 audience types: Adult General, Academic, Professional, Young Learners, Pre-primary
  - 3 datasets: Learning Objectives (Skills), Grammar, Vocabulary

  **External References**:
  - GSE Toolkit URL: `https://english.com/gse/teacher-toolkit/user/lo`
  - GSE Toolkit main.js: `https://english.com/gse/teacher-toolkit/user/main.js`
  - Pearson GSE Resources: `https://www.pearson.com/languages/why-pearson/the-global-scale-of-english/resources.html`

  **WHY Each Reference Matters**:
  - The saved HTML source shows the AngularJS module structure — search for `ng-app`, `$http`, `$resource`, and factory/service definitions to find API call patterns
  - main.js is a webpack bundle — search for string literals containing `/api/`, `/v1/`, `$http.get`, `$http.post` to extract all endpoints
  - The vocabulary endpoint response structure tells us what fields exist in the data, which directly maps to DB columns
  - The descriptors endpoint behavior determines whether we need Playwright fallback or can use direct API calls

  **Acceptance Criteria**:

  **Agent-Executed QA Scenarios:**

  ```
  Scenario: Vocabulary API returns valid paginated data
    Tool: Bash (curl)
    Preconditions: Internet access available
    Steps:
      1. curl -s "https://english.com/gse/teacher-toolkit/api/v1/vocabulary?page=1&pageSize=5" | python3 -m json.tool
      2. Assert: HTTP status is 200
      3. Assert: Response contains a data array with 5 items
      4. Assert: Each item has fields for word, GSE level, part of speech
      5. Record the exact field names returned
    Expected Result: Valid JSON response with vocabulary items and pagination metadata
    Evidence: Response body saved to `.sisyphus/evidence/task-1-vocab-api-sample.json`

  Scenario: Descriptors API behavior documented
    Tool: Bash (curl)
    Preconditions: Internet access available
    Steps:
      1. Test GET: curl -s -w "\n%{http_code}" "https://english.com/gse/teacher-toolkit/api/v1/descriptors/search"
      2. Test POST with empty body: curl -s -w "\n%{http_code}" -X POST -H "Content-Type: application/json" -d '{}' "https://english.com/gse/teacher-toolkit/api/v1/descriptors/search"
      3. Test POST with audience filter: curl -s -w "\n%{http_code}" -X POST -H "Content-Type: application/json" -d '{"audience":"adult"}' "https://english.com/gse/teacher-toolkit/api/v1/descriptors/search"
      4. Record HTTP status and response for each attempt
    Expected Result: Document which request formats work (200) vs fail (500), or confirm all fail
    Evidence: All responses saved to `.sisyphus/evidence/task-1-descriptors-api-tests.txt`

  Scenario: Network interception captures frontend API calls
    Tool: Playwright (playwright skill)
    Preconditions: None
    Steps:
      1. Navigate to: https://english.com/gse/teacher-toolkit/user/lo
      2. Set up network request interception before page load
      3. Dismiss cookie banner (click accept/close button)
      4. Wait for DataTable to load (wait for .dataTables_wrapper visible, timeout: 15s)
      5. Record ALL XHR/fetch requests made by the page (URL, method, headers, body)
      6. Change audience filter dropdown → record new API calls triggered
      7. Change dataset tab (Grammar, Vocabulary) → record API calls for each
      8. Click Export button → record any API calls or client-side data processing
      9. Screenshot: .sisyphus/evidence/task-1-toolkit-loaded.png
    Expected Result: Complete list of API endpoints, request formats, and response structures for all 3 datasets
    Evidence: `.sisyphus/evidence/task-1-network-log.json`, `.sisyphus/evidence/task-1-toolkit-loaded.png`

  Scenario: Audience type parameter values identified
    Tool: Playwright (playwright skill) or Bash (curl)
    Preconditions: Toolkit loaded or API accessible
    Steps:
      1. From network interception or main.js analysis, extract all valid audience type values
      2. Test vocabulary API with each audience param: curl "https://english.com/gse/teacher-toolkit/api/v1/vocabulary?audience={value}&pageSize=1"
      3. Record total count for each audience type
      4. Assert: At least 5 distinct audience types identified
    Expected Result: List of audience type parameter values with record counts
    Evidence: `.sisyphus/evidence/task-1-audience-types.json`
  ```

  **Output Deliverable**: 
  Create a file `.sisyphus/evidence/task-1-api-mapping.md` documenting:
  - All discovered API endpoints (URL, method, params, response schema)
  - Working vs broken endpoints
  - Audience type parameter values
  - Pagination limits
  - Rate limiting behavior
  - Recommended strategy for each dataset (API vs Playwright export)
  - Field name mapping: API response fields → planned DB columns

  **Commit**: NO (exploratory task, no permanent code)

---

- [x] 2. Fetch GSE Vocabulary via API

  **What to do**:
  - Write a script to fetch ALL vocabulary data from the GSE Vocabulary API
  - Use pagination: `pageSize=10000`, iterate through all pages until total items reached (~41,402 items, ~5 pages)
  - Fetch data for ALL audience types — either in separate requests per audience or confirm if default returns all
  - Save raw API responses as JSON files for later parsing
  - Add 2-second delay between requests to avoid rate limiting
  - Handle network errors with retry logic (3 retries with exponential backoff)
  - Use the exact endpoint format and params discovered in Task 1

  **Must NOT do**:
  - Do NOT insert data into database — this task is ONLY for fetching
  - Do NOT parse/transform the data — raw JSON storage only
  - Do NOT create more than 50 requests total

  **Recommended Agent Profile**:
  - **Category**: `unspecified-high`
    - Reason: Straightforward API fetching with pagination, not visually or algorithmically complex, but needs reliable error handling for large data volumes
  - **Skills**: [`playwright`]
    - `playwright`: May need browser context for cookie/session handling if API requires it; also useful if API fails and need to fall back to browser export
  - **Skills Evaluated but Omitted**:
    - `efa-db`: Not needed — no database work in this task
    - `xlsx`: Not needed — working with JSON API responses

  **Parallelization**:
  - **Can Run In Parallel**: YES
  - **Parallel Group**: Wave 2 (with Tasks 3, 4, 5)
  - **Blocks**: Task 6 (vocabulary insertion)
  - **Blocked By**: Task 1 (API recon must complete first)

  **References**:

  **Pattern References**:
  - `.sisyphus/evidence/task-1-api-mapping.md` — Contains the exact API endpoint format, query params, pagination details, and response schema discovered in Task 1

  **API/Type References**:
  - Vocabulary API: `GET https://english.com/gse/teacher-toolkit/api/v1/vocabulary?page={N}&pageSize=10000` (exact params from Task 1)
  - Expected fields: word, GSE level, part of speech, CEFR level, audience type, topic, definitions (exact field names from Task 1 mapping)

  **WHY Each Reference Matters**:
  - Task 1's API mapping is the ONLY source of truth for endpoint format — do NOT guess at parameters
  - The audience type values discovered in Task 1 determine how many separate API calls are needed

  **Acceptance Criteria**:

  **Agent-Executed QA Scenarios:**

  ```
  Scenario: All vocabulary data fetched successfully
    Tool: Bash
    Preconditions: Task 1 API mapping complete
    Steps:
      1. Run the vocabulary fetch script
      2. Count total records across all saved JSON files: cat data/gse_vocabulary_*.json | python3 -c "import json,sys; data=[json.loads(l) for l in sys.stdin]; print(sum(len(d.get('data',d.get('items',[]))) for d in data))"
      3. Assert: Total records ≥ 40,000 (expected ~41,402)
      4. Spot check: Parse first file, verify each record has word, gse_level, part_of_speech fields
      5. Assert: No empty JSON files (all files > 1KB)
    Expected Result: ~41,402 vocabulary records saved across JSON files
    Evidence: `.sisyphus/evidence/task-2-vocab-fetch-summary.txt` (file count, total records, sample record)

  Scenario: All audience types represented in fetched data
    Tool: Bash
    Preconditions: JSON files saved
    Steps:
      1. Parse all JSON files and extract unique audience type values
      2. Assert: At least 4-5 distinct audience types present
      3. Count records per audience type
    Expected Result: Vocabulary data covers all requested audience types
    Evidence: `.sisyphus/evidence/task-2-audience-coverage.txt`

  Scenario: Error handling works for network failures
    Tool: Bash
    Preconditions: Script written
    Steps:
      1. Verify script source code contains retry logic (grep for "retry" or "backoff")
      2. Verify script has delay between requests (grep for "sleep" or "setTimeout" or "time.sleep")
    Expected Result: Script has retry and rate-limiting safeguards
    Evidence: Script source code inspection
  ```

  **Commit**: YES (groups with Task 6 — vocabulary pipeline)
  - Message: `feat(gse): add vocabulary data fetching script`
  - Files: `scripts/fetch_gse_vocabulary.py` (or .ts)
  - Pre-commit: Verify JSON files are non-empty

---

- [x] 3. Export GSE Learning Objectives via Playwright

  **What to do**:
  - Use Playwright to navigate to the GSE Teacher Toolkit Learning Objectives page
  - Dismiss the cookie banner
  - For EACH of the 5 audience types:
    1. Select the audience type from the filter dropdown
    2. Wait for DataTable to reload
    3. Click the Excel/CSV export button
    4. Save the downloaded file with a descriptive name: `gse_lo_{audience_type}.xlsx`
  - If Task 1 discovered that the descriptors API works with specific params, use API calls instead (preferred)
  - Handle slow page loads — wait for DataTable to finish loading before export
  - If export button downloads only visible rows, check for "Show All" or increase page size first
  - Save all exported files to `data/exports/learning_objectives/`

  **Must NOT do**:
  - Do NOT parse the exported files — raw file storage only
  - Do NOT insert data into database
  - Do NOT modify any UI elements beyond necessary filter changes

  **Recommended Agent Profile**:
  - **Category**: `unspecified-high`
    - Reason: Browser automation with repetitive filter-and-export workflow, needs careful waits and file download handling
  - **Skills**: [`playwright`]
    - `playwright`: Core skill — all work is browser automation
  - **Skills Evaluated but Omitted**:
    - `efa-db`: Not needed — no database work
    - `xlsx`: Not needed yet — no file parsing

  **Parallelization**:
  - **Can Run In Parallel**: YES
  - **Parallel Group**: Wave 2 (with Tasks 2, 4, 5)
  - **Blocks**: Task 7 (LO insertion)
  - **Blocked By**: Task 1 (API recon for UI flow and fallback strategy)

  **References**:

  **Pattern References**:
  - `.sisyphus/evidence/task-1-api-mapping.md` — Contains the UI flow for export (cookie banner selector, filter dropdown selectors, export button selector)
  - `.sisyphus/evidence/task-1-toolkit-loaded.png` — Screenshot showing the toolkit UI layout

  **API/Type References**:
  - If descriptors API works: `POST https://english.com/gse/teacher-toolkit/api/v1/descriptors/search` with params from Task 1
  - Toolkit URL: `https://english.com/gse/teacher-toolkit/user/lo`

  **External References**:
  - DataTables export: The toolkit uses `download.js` for client-side export — files are generated in-browser, not downloaded from server

  **WHY Each Reference Matters**:
  - Task 1's UI flow documentation tells the exact selectors to use for cookie banner dismissal, audience filter, and export button
  - If descriptors API was found to work in Task 1, skip Playwright entirely and use API calls (much faster and more reliable)

  **Acceptance Criteria**:

  **Agent-Executed QA Scenarios:**

  ```
  Scenario: Learning Objectives exported for all 5 audience types
    Tool: Playwright (playwright skill)
    Preconditions: Internet access, Task 1 API mapping available
    Steps:
      1. Navigate to: https://english.com/gse/teacher-toolkit/user/lo
      2. Dismiss cookie banner (selector from Task 1)
      3. Wait for DataTable to load (wait for .dataTables_wrapper, timeout: 15s)
      4. For each audience type [Adult General, Academic, Professional, Young Learners, Pre-primary]:
         a. Select audience from filter dropdown
         b. Wait for table reload (timeout: 10s)
         c. If pagination exists, set to "Show All" or max page size
         d. Click Export to Excel button
         e. Wait for file download (timeout: 30s)
         f. Verify file saved to data/exports/learning_objectives/
      5. Assert: 5 Excel/CSV files exist in data/exports/learning_objectives/
      6. Assert: Each file size > 1KB (not empty)
      7. Screenshot after each export: .sisyphus/evidence/task-3-lo-{audience}.png
    Expected Result: 5 non-empty export files, one per audience type
    Evidence: `.sisyphus/evidence/task-3-lo-*.png`, file listing with sizes

  Scenario: Exported files contain expected columns
    Tool: Bash
    Preconditions: Export files downloaded
    Steps:
      1. Use python3 with openpyxl or pandas to read header row of first export file
      2. Assert: Headers include columns for GSE Level, CEFR Level, Skill, Descriptor
      3. Count total rows in each file
      4. Assert: Each file has > 100 rows (learning objectives are substantial)
    Expected Result: All files have expected structure with meaningful data
    Evidence: `.sisyphus/evidence/task-3-file-structure.txt`
  ```

  **Commit**: YES (groups with Task 7 — LO pipeline)
  - Message: `feat(gse): add learning objectives export via Playwright`
  - Files: `scripts/export_gse_learning_objectives.py` (or .ts)

---

- [x] 4. Export GSE Grammar via Playwright

  **What to do**:
  - Use Playwright to navigate to the GSE Teacher Toolkit Grammar page/tab
  - Dismiss the cookie banner (if not already dismissed from shared session)
  - For EACH applicable audience type (Grammar may not have all 5 — check during export):
    1. Select the audience type from the filter dropdown
    2. Wait for DataTable to reload
    3. Click the Excel/CSV export button
    4. Save the downloaded file: `gse_grammar_{audience_type}.xlsx`
  - If Task 1 discovered that grammar data uses the same descriptors API, try API first
  - Handle case where some audience types have no grammar data — skip gracefully
  - Save all exported files to `data/exports/grammar/`

  **Must NOT do**:
  - Do NOT parse the exported files — raw file storage only
  - Do NOT insert data into database
  - Do NOT crash on empty datasets — handle gracefully

  **Recommended Agent Profile**:
  - **Category**: `unspecified-high`
    - Reason: Same browser automation workflow as Task 3 but for grammar data
  - **Skills**: [`playwright`]
    - `playwright`: Core skill for browser automation
  - **Skills Evaluated but Omitted**:
    - `efa-db`: Not needed — no database work

  **Parallelization**:
  - **Can Run In Parallel**: YES
  - **Parallel Group**: Wave 2 (with Tasks 2, 3, 5)
  - **Blocks**: Task 8 (grammar insertion)
  - **Blocked By**: Task 1 (API recon)

  **References**:

  **Pattern References**:
  - `.sisyphus/evidence/task-1-api-mapping.md` — Grammar tab URL/selector, export button location
  - Task 3 script (if written first) — same export pattern, can reuse with minor modifications

  **API/Type References**:
  - Grammar may use same descriptors endpoint with different filter params
  - Toolkit Grammar tab: `https://english.com/gse/teacher-toolkit/user/grammar` (or tab within LO page)

  **WHY Each Reference Matters**:
  - Grammar may share the same UI workflow as Learning Objectives but with a different tab or filter — Task 1 mapping clarifies this

  **Acceptance Criteria**:

  **Agent-Executed QA Scenarios:**

  ```
  Scenario: Grammar data exported for applicable audience types
    Tool: Playwright (playwright skill)
    Preconditions: Internet access, Task 1 mapping available
    Steps:
      1. Navigate to GSE Toolkit grammar section (URL from Task 1)
      2. Dismiss cookie banner if present
      3. Wait for DataTable to load
      4. For each audience type:
         a. Select audience filter
         b. Wait for table reload
         c. If table has data (rows > 0): export to Excel
         d. If table is empty: log "No grammar data for {audience}" and skip
         e. Save file to data/exports/grammar/gse_grammar_{audience}.xlsx
      5. Assert: At least 1 non-empty export file exists
      6. Assert: Each exported file > 1KB
      7. Screenshot: .sisyphus/evidence/task-4-grammar-{audience}.png
    Expected Result: Grammar export files for all applicable audience types
    Evidence: `.sisyphus/evidence/task-4-grammar-*.png`, file listing

  Scenario: Grammar files contain expected structure
    Tool: Bash
    Preconditions: Export files exist
    Steps:
      1. Read header row of grammar export file
      2. Assert: Headers include GSE Level, Grammar Topic, Can-Do statement, Example
      3. Count total rows across all files
      4. Assert: Total rows > 50 (grammar items are less numerous than vocabulary)
    Expected Result: Grammar data has expected columns and meaningful content
    Evidence: `.sisyphus/evidence/task-4-grammar-structure.txt`
  ```

  **Commit**: YES (groups with Task 8 — grammar pipeline)
  - Message: `feat(gse): add grammar data export via Playwright`
  - Files: `scripts/export_gse_grammar.py` (or .ts)

---

- [x] 5. Create PostgreSQL Tables for GSE Data

  **What to do**:
  - Create 3 new tables in `efa_dev_db` following existing schema patterns
  - Use the efa-db skill to connect to the DEV database
  - Table designs (to be refined based on Task 1 field mapping):

  **`gse_learning_objectives`**:
  ```sql
  CREATE TABLE gse_learning_objectives (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    gse_level INTEGER NOT NULL,
    cefr_level VARCHAR(2) NOT NULL,
    descriptor TEXT NOT NULL,
    skill VARCHAR(20),          -- Reading, Writing, Speaking, Listening
    audience_type VARCHAR(30) NOT NULL,  -- adult_general, academic, professional, young_learners, pre_primary
    learner_type VARCHAR(50),
    source_id VARCHAR(50),      -- Original ID from GSE system
    source TEXT,                 -- Source reference
    source_url TEXT,
    create_time TIMESTAMPTZ DEFAULT NOW(),
    update_time TIMESTAMPTZ DEFAULT NOW()
  );
  ```

  **`gse_grammar`**:
  ```sql
  CREATE TABLE gse_grammar (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    gse_level INTEGER NOT NULL,
    cefr_level VARCHAR(2) NOT NULL,
    grammar_topic TEXT NOT NULL,
    sub_topic TEXT,
    can_do_statement TEXT,
    example TEXT,
    audience_type VARCHAR(30) NOT NULL,
    source_id VARCHAR(50),
    source_url TEXT,
    create_time TIMESTAMPTZ DEFAULT NOW(),
    update_time TIMESTAMPTZ DEFAULT NOW()
  );
  ```

  **`gse_vocabulary`**:
  ```sql
  CREATE TABLE gse_vocabulary (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    word VARCHAR(200) NOT NULL,
    part_of_speech VARCHAR(30),
    gse_level INTEGER NOT NULL,
    cefr_level VARCHAR(2) NOT NULL,
    definition TEXT,
    topic VARCHAR(100),
    audience_type VARCHAR(30) NOT NULL,
    source_id VARCHAR(50),
    source_url TEXT,
    create_time TIMESTAMPTZ DEFAULT NOW(),
    update_time TIMESTAMPTZ DEFAULT NOW()
  );
  ```

  - **IMPORTANT**: Adjust column names and types based on actual field names discovered in Task 1
  - Add comments on tables describing their purpose
  - Do NOT add indexes beyond the primary key unless needed for import deduplication

  **Must NOT do**:
  - Do NOT modify existing EVP/EGP tables
  - Do NOT add foreign keys between GSE tables and EVP/EGP tables
  - Do NOT create indexes unnecessarily
  - Do NOT use `SERIAL` IDs — use UUID only (matching existing pattern)

  **Recommended Agent Profile**:
  - **Category**: `quick`
    - Reason: Straightforward DDL execution — just running CREATE TABLE statements
  - **Skills**: [`efa-db`]
    - `efa-db`: Required for database connection to efa_dev_db
  - **Skills Evaluated but Omitted**:
    - `playwright`: Not needed — no browser work

  **Parallelization**:
  - **Can Run In Parallel**: YES
  - **Parallel Group**: Wave 2 (with Tasks 2, 3, 4)
  - **Blocks**: Tasks 6, 7, 8 (all insertion tasks)
  - **Blocked By**: Task 1 (field mapping determines exact column definitions)

  **References**:

  **Pattern References**:
  - Existing table `evp_words`: `id` (uuid), `baseword`, `guideword`, `cefr_level` (varchar(2)), `part_of_speech`, `topic`, `pronunciation`, `word_type`, `source_url`, `create_time`, `update_time`
  - Existing table `evp_word_senses`: `id` (uuid), `word_id` (FK→evp_words), `definition`, `label`, `dict_example`, `learner_example`, `create_time`, `update_time`
  - Existing table `egp_grammar_items`: `id` (uuid), `item_number`, `super_category`, `sub_category`, `cefr_level` (varchar(2)), `lexical_range`, `guideword`, `can_do_statement`, `example`, `create_time`, `update_time`

  **API/Type References**:
  - `.sisyphus/evidence/task-1-api-mapping.md` — Contains the exact field names from API responses that map to DB columns

  **Documentation References**:
  - `.opencode/skills/efa-db/SKILL.md` — Database connection instructions (DEV environment)
  - DB connection: PostgreSQL at `111.229.142.51:5432`, database `efa_dev_db`

  **WHY Each Reference Matters**:
  - Existing EVP/EGP tables establish the naming convention (snake_case, uuid, timestamps) — follow exactly
  - Task 1's field mapping determines the actual column names and types — DDL may need adjustment from the draft above

  **Acceptance Criteria**:

  **Agent-Executed QA Scenarios:**

  ```
  Scenario: All 3 GSE tables created successfully
    Tool: Bash (efa-db skill)
    Preconditions: efa-db skill loaded, DEV environment accessible
    Steps:
      1. Connect to efa_dev_db via efa-db skill
      2. Run: SELECT table_name FROM information_schema.tables WHERE table_schema='public' AND table_name LIKE 'gse_%';
      3. Assert: Result contains gse_learning_objectives, gse_grammar, gse_vocabulary
      4. For each table, run: SELECT column_name, data_type FROM information_schema.columns WHERE table_name = '{table}' ORDER BY ordinal_position;
      5. Assert: Each table has id (uuid), create_time (timestamptz), update_time (timestamptz)
      6. Assert: gse_vocabulary has word, gse_level, cefr_level, audience_type columns
      7. Assert: gse_learning_objectives has descriptor, skill, gse_level, cefr_level, audience_type columns
      8. Assert: gse_grammar has grammar_topic, gse_level, cefr_level, audience_type columns
    Expected Result: All 3 tables exist with correct schema
    Evidence: `.sisyphus/evidence/task-5-table-schemas.txt` (DDL output for each table)

  Scenario: Tables are empty and ready for data insertion
    Tool: Bash (efa-db skill)
    Preconditions: Tables created
    Steps:
      1. SELECT COUNT(*) FROM gse_learning_objectives;
      2. SELECT COUNT(*) FROM gse_grammar;
      3. SELECT COUNT(*) FROM gse_vocabulary;
      4. Assert: All counts are 0
    Expected Result: Clean empty tables ready for data
    Evidence: Count query results

  Scenario: Existing EVP/EGP tables unmodified
    Tool: Bash (efa-db skill)
    Preconditions: GSE tables created
    Steps:
      1. SELECT COUNT(*) FROM evp_words;
      2. SELECT COUNT(*) FROM evp_word_senses;
      3. SELECT COUNT(*) FROM egp_grammar_items;
      4. Assert: Counts match pre-existing values (non-zero, unchanged)
    Expected Result: No data loss in existing tables
    Evidence: `.sisyphus/evidence/task-5-existing-tables-check.txt`
  ```

  **Commit**: YES
  - Message: `feat(gse): create GSE database tables (learning_objectives, grammar, vocabulary)`
  - Files: `scripts/create_gse_tables.sql`
  - Pre-commit: Verify tables exist via SQL query

---

- [x] 6. Parse & Insert GSE Vocabulary Data

  **What to do**:
  - Read the JSON files saved by Task 2 (vocabulary API responses)
  - Parse each record and map API field names to `gse_vocabulary` table columns (using Task 1 field mapping)
  - Compute CEFR level from GSE level if not provided: 10-29=A1, 30-42=A2, 43-58=B1, 59-75=B2, 76-84=C1, 85-90=C2
  - Deduplicate records — same word + same audience_type + same gse_level = duplicate
  - Insert into `gse_vocabulary` table using batch INSERT (1000 rows per batch for performance)
  - Set `source_url` to the API endpoint URL used to fetch the data
  - Handle special characters in words (accents, hyphens, apostrophes)
  - Log progress: "Inserted X/Y records..."

  **Must NOT do**:
  - Do NOT truncate or drop the table if data already exists — use INSERT ON CONFLICT DO NOTHING or check for existing data first
  - Do NOT insert duplicates
  - Do NOT modify the raw JSON files from Task 2

  **Recommended Agent Profile**:
  - **Category**: `unspecified-high`
    - Reason: Data transformation and bulk database insertion with deduplication logic
  - **Skills**: [`efa-db`]
    - `efa-db`: Required for database INSERT operations
  - **Skills Evaluated but Omitted**:
    - `playwright`: Not needed — no browser work
    - `xlsx`: Not needed — working with JSON data

  **Parallelization**:
  - **Can Run In Parallel**: YES
  - **Parallel Group**: Wave 3 (with Tasks 7, 8)
  - **Blocks**: Task 9 (verification)
  - **Blocked By**: Task 2 (vocabulary data), Task 5 (database tables)

  **References**:

  **Pattern References**:
  - `.sisyphus/evidence/task-1-api-mapping.md` — Field name mapping: API response fields → DB columns
  - Data files: `data/gse_vocabulary_*.json` (from Task 2)

  **API/Type References**:
  - `gse_vocabulary` table schema (from Task 5)
  - GSE-CEFR mapping: 10-29=A1, 30-42=A2, 43-58=B1, 59-75=B2, 76-84=C1, 85-90=C2

  **Documentation References**:
  - `.opencode/skills/efa-db/SKILL.md` — Database connection for Admin mode (needed for INSERT)

  **WHY Each Reference Matters**:
  - Task 1 mapping is essential — API field names may differ from DB column names (e.g., `pos` → `part_of_speech`)
  - CEFR mapping ensures every record has both GSE and CEFR levels even if API only provides one

  **Acceptance Criteria**:

  **Agent-Executed QA Scenarios:**

  ```
  Scenario: All vocabulary records inserted
    Tool: Bash (efa-db skill)
    Preconditions: Task 2 JSON files exist, Task 5 tables created
    Steps:
      1. Run the insertion script
      2. SELECT COUNT(*) FROM gse_vocabulary;
      3. Assert: Count ≥ 40,000 (expected ~41,402)
      4. SELECT audience_type, COUNT(*) FROM gse_vocabulary GROUP BY audience_type ORDER BY audience_type;
      5. Assert: Multiple audience types present with significant counts
    Expected Result: ~41,402 vocabulary records in database across audience types
    Evidence: `.sisyphus/evidence/task-6-vocab-insert-counts.txt`

  Scenario: No NULL critical fields
    Tool: Bash (efa-db skill)
    Preconditions: Data inserted
    Steps:
      1. SELECT COUNT(*) FROM gse_vocabulary WHERE word IS NULL;
      2. SELECT COUNT(*) FROM gse_vocabulary WHERE gse_level IS NULL;
      3. SELECT COUNT(*) FROM gse_vocabulary WHERE cefr_level IS NULL;
      4. SELECT COUNT(*) FROM gse_vocabulary WHERE audience_type IS NULL;
      5. Assert: All counts are 0
    Expected Result: Zero NULL values in critical columns
    Evidence: `.sisyphus/evidence/task-6-null-check.txt`

  Scenario: CEFR levels correctly mapped
    Tool: Bash (efa-db skill)
    Preconditions: Data inserted
    Steps:
      1. SELECT DISTINCT gse_level, cefr_level FROM gse_vocabulary ORDER BY gse_level LIMIT 20;
      2. Assert: gse_level 10-29 maps to cefr_level 'A1'
      3. Assert: gse_level 30-42 maps to cefr_level 'A2'
      4. Assert: gse_level 85-90 maps to cefr_level 'C2'
    Expected Result: GSE-to-CEFR mapping is correct
    Evidence: `.sisyphus/evidence/task-6-cefr-mapping.txt`

  Scenario: No duplicate records
    Tool: Bash (efa-db skill)
    Preconditions: Data inserted
    Steps:
      1. SELECT word, audience_type, gse_level, COUNT(*) as cnt FROM gse_vocabulary GROUP BY word, audience_type, gse_level HAVING COUNT(*) > 1 LIMIT 10;
      2. Assert: Query returns 0 rows (no duplicates)
    Expected Result: No duplicate word+audience+level combinations
    Evidence: `.sisyphus/evidence/task-6-dedup-check.txt`
  ```

  **Commit**: YES
  - Message: `feat(gse): insert vocabulary data into gse_vocabulary table`
  - Files: `scripts/insert_gse_vocabulary.py` (or .ts)
  - Pre-commit: SQL count check

---

- [x] 7. Parse & Insert GSE Learning Objectives Data

  **What to do**:
  - Read the Excel/CSV files saved by Task 3 (or API response files if descriptors API worked)
  - Parse each record and map column names to `gse_learning_objectives` table columns
  - Handle Excel file reading: use openpyxl (Python) or xlsx skill
  - Compute CEFR level from GSE level if not provided
  - Deduplicate: same descriptor + audience_type + gse_level + skill = duplicate
  - Insert into `gse_learning_objectives` table using batch INSERT
  - Set `source_url` to the toolkit URL or API endpoint
  - Handle multi-line descriptor text (some Can-Do statements span multiple lines)

  **Must NOT do**:
  - Do NOT modify the exported files from Task 3
  - Do NOT insert duplicates
  - Do NOT truncate existing data

  **Recommended Agent Profile**:
  - **Category**: `unspecified-high`
    - Reason: Excel parsing + data transformation + bulk DB insertion
  - **Skills**: [`efa-db`, `xlsx`]
    - `efa-db`: Required for database INSERT operations
    - `xlsx`: Useful for parsing Excel export files if that format was used
  - **Skills Evaluated but Omitted**:
    - `playwright`: Not needed — no browser work in this task

  **Parallelization**:
  - **Can Run In Parallel**: YES
  - **Parallel Group**: Wave 3 (with Tasks 6, 8)
  - **Blocks**: Task 9 (verification)
  - **Blocked By**: Task 3 (LO data), Task 5 (database tables)

  **References**:

  **Pattern References**:
  - `.sisyphus/evidence/task-1-api-mapping.md` — Column mapping from export headers to DB columns
  - Data files: `data/exports/learning_objectives/gse_lo_*.xlsx` (from Task 3)

  **API/Type References**:
  - `gse_learning_objectives` table schema (from Task 5)

  **Documentation References**:
  - `.opencode/skills/efa-db/SKILL.md` — Admin mode for INSERT
  - `.opencode/skills/xlsx/SKILL.md` — Excel file reading (if needed)

  **WHY Each Reference Matters**:
  - Excel column headers may differ from planned DB column names — Task 1 mapping provides the translation
  - Multi-line text in descriptors needs proper handling to avoid truncation or parsing errors

  **Acceptance Criteria**:

  **Agent-Executed QA Scenarios:**

  ```
  Scenario: All learning objectives inserted
    Tool: Bash (efa-db skill)
    Preconditions: Task 3 exports exist, Task 5 tables created
    Steps:
      1. Run the insertion script
      2. SELECT COUNT(*) FROM gse_learning_objectives;
      3. Assert: Count > 500 (learning objectives are substantial)
      4. SELECT audience_type, COUNT(*) FROM gse_learning_objectives GROUP BY audience_type ORDER BY audience_type;
      5. Assert: 5 audience types present (or document which types have LO data)
      6. SELECT skill, COUNT(*) FROM gse_learning_objectives GROUP BY skill ORDER BY skill;
      7. Assert: At least 4 skills present (Reading, Writing, Speaking, Listening)
    Expected Result: Learning objectives data for all audience types and skills
    Evidence: `.sisyphus/evidence/task-7-lo-insert-counts.txt`

  Scenario: No NULL critical fields
    Tool: Bash (efa-db skill)
    Preconditions: Data inserted
    Steps:
      1. SELECT COUNT(*) FROM gse_learning_objectives WHERE descriptor IS NULL OR descriptor = '';
      2. SELECT COUNT(*) FROM gse_learning_objectives WHERE gse_level IS NULL;
      3. SELECT COUNT(*) FROM gse_learning_objectives WHERE cefr_level IS NULL;
      4. Assert: All counts are 0
    Expected Result: Zero NULL/empty values in critical columns
    Evidence: `.sisyphus/evidence/task-7-null-check.txt`
  ```

  **Commit**: YES
  - Message: `feat(gse): insert learning objectives data into gse_learning_objectives table`
  - Files: `scripts/insert_gse_learning_objectives.py` (or .ts)

---

- [x] 8. Parse & Insert GSE Grammar Data

  **What to do**:
  - Read the Excel/CSV files saved by Task 4 (or API response if descriptors API worked for grammar)
  - Parse each record and map to `gse_grammar` table columns
  - Compute CEFR level from GSE level if not provided
  - Deduplicate: same grammar_topic + audience_type + gse_level = duplicate
  - Insert into `gse_grammar` table using batch INSERT
  - Handle case where some audience types have no grammar data — log and continue

  **Must NOT do**:
  - Do NOT modify exported files
  - Do NOT insert duplicates

  **Recommended Agent Profile**:
  - **Category**: `unspecified-high`
    - Reason: Excel parsing + data transformation + bulk DB insertion (same pattern as Task 7)
  - **Skills**: [`efa-db`, `xlsx`]
    - `efa-db`: Required for INSERT
    - `xlsx`: For Excel file parsing
  - **Skills Evaluated but Omitted**:
    - `playwright`: Not needed

  **Parallelization**:
  - **Can Run In Parallel**: YES
  - **Parallel Group**: Wave 3 (with Tasks 6, 7)
  - **Blocks**: Task 9 (verification)
  - **Blocked By**: Task 4 (grammar data), Task 5 (database tables)

  **References**:

  **Pattern References**:
  - `.sisyphus/evidence/task-1-api-mapping.md` — Column mapping
  - Data files: `data/exports/grammar/gse_grammar_*.xlsx` (from Task 4)
  - Task 7 script — same pattern, can reference for Excel parsing logic

  **API/Type References**:
  - `gse_grammar` table schema (from Task 5)

  **Documentation References**:
  - `.opencode/skills/efa-db/SKILL.md` — Admin mode
  - Existing `egp_grammar_items` table — reference for how grammar data is structured in this project

  **WHY Each Reference Matters**:
  - `egp_grammar_items` shows how EGP grammar was stored — GSE grammar should follow similar conventions where applicable (e.g., super_category/sub_category structure)

  **Acceptance Criteria**:

  **Agent-Executed QA Scenarios:**

  ```
  Scenario: Grammar data inserted
    Tool: Bash (efa-db skill)
    Preconditions: Task 4 exports exist, Task 5 tables created
    Steps:
      1. Run the insertion script
      2. SELECT COUNT(*) FROM gse_grammar;
      3. Assert: Count > 50 (grammar items are less numerous)
      4. SELECT audience_type, COUNT(*) FROM gse_grammar GROUP BY audience_type;
      5. Assert: At least 1 audience type present
    Expected Result: Grammar data in database
    Evidence: `.sisyphus/evidence/task-8-grammar-insert-counts.txt`

  Scenario: No NULL critical fields
    Tool: Bash (efa-db skill)
    Steps:
      1. SELECT COUNT(*) FROM gse_grammar WHERE grammar_topic IS NULL OR grammar_topic = '';
      2. SELECT COUNT(*) FROM gse_grammar WHERE gse_level IS NULL;
      3. Assert: All counts are 0
    Expected Result: Zero NULL values in critical columns
    Evidence: `.sisyphus/evidence/task-8-null-check.txt`
  ```

  **Commit**: YES
  - Message: `feat(gse): insert grammar data into gse_grammar table`
  - Files: `scripts/insert_gse_grammar.py` (or .ts)

---

- [x] 9. Full Data Verification & Integrity Checks

  **What to do**:
  - Run comprehensive SQL queries to verify ALL data across all 3 tables
  - Check row counts against expected totals
  - Verify audience type coverage
  - Verify GSE-CEFR mapping consistency
  - Verify no orphan records or data corruption
  - Cross-check vocabulary count against API total (41,402)
  - Generate a summary report

  **Must NOT do**:
  - Do NOT modify any data
  - Do NOT add indexes or constraints (unless specifically needed for performance)
  - Do NOT create application-level integrations

  **Recommended Agent Profile**:
  - **Category**: `quick`
    - Reason: Pure SQL verification — just running queries and checking results
  - **Skills**: [`efa-db`]
    - `efa-db`: Required for all database queries
  - **Skills Evaluated but Omitted**:
    - Everything else — this is purely a verification task

  **Parallelization**:
  - **Can Run In Parallel**: NO
  - **Parallel Group**: Wave 4 (solo — final task)
  - **Blocks**: None (this is the final task)
  - **Blocked By**: Tasks 6, 7, 8 (all data must be inserted first)

  **References**:

  **Pattern References**:
  - All previous task evidence files in `.sisyphus/evidence/`

  **API/Type References**:
  - Expected vocabulary total: ~41,402 (from API pagination metadata)
  - GSE-CEFR mapping: 10-29=A1, 30-42=A2, 43-58=B1, 59-75=B2, 76-84=C1, 85-90=C2

  **Documentation References**:
  - `.opencode/skills/efa-db/SKILL.md` — Read-only mode sufficient for verification

  **Acceptance Criteria**:

  **Agent-Executed QA Scenarios:**

  ```
  Scenario: Complete data summary
    Tool: Bash (efa-db skill)
    Preconditions: All insertion tasks complete
    Steps:
      1. SELECT 'gse_vocabulary' as table_name, COUNT(*) as total FROM gse_vocabulary
         UNION ALL
         SELECT 'gse_learning_objectives', COUNT(*) FROM gse_learning_objectives
         UNION ALL
         SELECT 'gse_grammar', COUNT(*) FROM gse_grammar;
      2. Assert: gse_vocabulary count ≥ 40,000
      3. Assert: gse_learning_objectives count > 500
      4. Assert: gse_grammar count > 50
    Expected Result: All tables have expected data volumes
    Evidence: `.sisyphus/evidence/task-9-total-counts.txt`

  Scenario: Audience type coverage
    Tool: Bash (efa-db skill)
    Steps:
      1. SELECT 'vocabulary' as dataset, audience_type, COUNT(*) FROM gse_vocabulary GROUP BY audience_type
         UNION ALL
         SELECT 'learning_objectives', audience_type, COUNT(*) FROM gse_learning_objectives GROUP BY audience_type
         UNION ALL
         SELECT 'grammar', audience_type, COUNT(*) FROM gse_grammar GROUP BY audience_type
         ORDER BY 1, 2;
      2. Assert: Vocabulary has ≥ 4 audience types
      3. Assert: Learning Objectives has ≥ 4 audience types
    Expected Result: Comprehensive audience coverage across datasets
    Evidence: `.sisyphus/evidence/task-9-audience-coverage.txt`

  Scenario: CEFR mapping consistency
    Tool: Bash (efa-db skill)
    Steps:
      1. SELECT DISTINCT gse_level, cefr_level FROM gse_vocabulary WHERE
         (gse_level BETWEEN 10 AND 29 AND cefr_level != 'A1') OR
         (gse_level BETWEEN 30 AND 42 AND cefr_level != 'A2') OR
         (gse_level BETWEEN 43 AND 58 AND cefr_level != 'B1') OR
         (gse_level BETWEEN 59 AND 75 AND cefr_level != 'B2') OR
         (gse_level BETWEEN 76 AND 84 AND cefr_level != 'C1') OR
         (gse_level BETWEEN 85 AND 90 AND cefr_level != 'C2');
      2. Assert: Query returns 0 rows (all mappings consistent)
      3. Repeat for gse_learning_objectives and gse_grammar
    Expected Result: Zero CEFR mapping inconsistencies
    Evidence: `.sisyphus/evidence/task-9-cefr-consistency.txt`

  Scenario: No NULL critical fields across all tables
    Tool: Bash (efa-db skill)
    Steps:
      1. SELECT 'vocab_word_null' as check, COUNT(*) FROM gse_vocabulary WHERE word IS NULL
         UNION ALL SELECT 'vocab_gse_null', COUNT(*) FROM gse_vocabulary WHERE gse_level IS NULL
         UNION ALL SELECT 'lo_descriptor_null', COUNT(*) FROM gse_learning_objectives WHERE descriptor IS NULL
         UNION ALL SELECT 'lo_gse_null', COUNT(*) FROM gse_learning_objectives WHERE gse_level IS NULL
         UNION ALL SELECT 'grammar_topic_null', COUNT(*) FROM gse_grammar WHERE grammar_topic IS NULL
         UNION ALL SELECT 'grammar_gse_null', COUNT(*) FROM gse_grammar WHERE gse_level IS NULL;
      2. Assert: ALL counts are 0
    Expected Result: Zero NULL values in any critical field across all tables
    Evidence: `.sisyphus/evidence/task-9-null-audit.txt`

  Scenario: Data sample spot check
    Tool: Bash (efa-db skill)
    Steps:
      1. SELECT word, gse_level, cefr_level, part_of_speech, audience_type FROM gse_vocabulary ORDER BY RANDOM() LIMIT 5;
      2. SELECT descriptor, skill, gse_level, cefr_level, audience_type FROM gse_learning_objectives ORDER BY RANDOM() LIMIT 5;
      3. SELECT grammar_topic, gse_level, cefr_level, audience_type FROM gse_grammar ORDER BY RANDOM() LIMIT 5;
      4. Assert: All sample rows have reasonable, human-readable content
      5. Assert: No garbled text, encoding issues, or placeholder values
    Expected Result: Random samples show clean, meaningful data
    Evidence: `.sisyphus/evidence/task-9-spot-check.txt`

  Scenario: Existing EVP/EGP data untouched
    Tool: Bash (efa-db skill)
    Steps:
      1. SELECT COUNT(*) FROM evp_words;
      2. SELECT COUNT(*) FROM evp_word_senses;
      3. SELECT COUNT(*) FROM egp_grammar_items;
      4. Assert: Counts match pre-project values (verify against Task 5 baseline)
    Expected Result: Zero impact on existing data
    Evidence: `.sisyphus/evidence/task-9-existing-data-preserved.txt`
  ```

  **Output Deliverable**:
  Generate final report at `.sisyphus/evidence/task-9-verification-report.md` containing:
  - Total row counts per table
  - Audience type breakdown per dataset
  - CEFR mapping validation results
  - NULL audit results
  - Random sample data
  - Comparison to expected totals
  - PASS/FAIL verdict for each check

  **Commit**: NO (verification only, no code changes)

---

## Commit Strategy

| After Task | Message | Files | Verification |
|------------|---------|-------|--------------|
| 1 | No commit (exploratory) | Evidence files only | API mapping documented |
| 2 | `feat(gse): add vocabulary data fetching script` | scripts/fetch_gse_vocabulary.py | JSON files non-empty |
| 3 | `feat(gse): add learning objectives export script` | scripts/export_gse_learning_objectives.py | Excel files non-empty |
| 4 | `feat(gse): add grammar data export script` | scripts/export_gse_grammar.py | Excel files non-empty |
| 5 | `feat(gse): create GSE database tables` | scripts/create_gse_tables.sql | Tables exist in DB |
| 2+6 | `feat(gse): insert vocabulary data (~41K records)` | scripts/insert_gse_vocabulary.py | COUNT(*) ≥ 40,000 |
| 3+7 | `feat(gse): insert learning objectives data` | scripts/insert_gse_learning_objectives.py | COUNT(*) > 500 |
| 4+8 | `feat(gse): insert grammar data` | scripts/insert_gse_grammar.py | COUNT(*) > 50 |
| 9 | No commit (verification only) | Evidence report only | All checks PASS |

---

## Success Criteria

### Verification Commands
```sql
-- Total record counts
SELECT 'gse_vocabulary' as tbl, COUNT(*) FROM gse_vocabulary
UNION ALL SELECT 'gse_learning_objectives', COUNT(*) FROM gse_learning_objectives
UNION ALL SELECT 'gse_grammar', COUNT(*) FROM gse_grammar;
-- Expected: vocabulary ≥ 40,000, LO > 500, grammar > 50

-- Audience coverage
SELECT audience_type, COUNT(*) FROM gse_vocabulary GROUP BY audience_type;
-- Expected: 4-5 audience types with significant counts

-- CEFR consistency
SELECT COUNT(*) FROM gse_vocabulary WHERE
  (gse_level BETWEEN 10 AND 29 AND cefr_level != 'A1') OR
  (gse_level BETWEEN 30 AND 42 AND cefr_level != 'A2');
-- Expected: 0

-- NULL audit
SELECT COUNT(*) FROM gse_vocabulary WHERE word IS NULL OR gse_level IS NULL;
-- Expected: 0
```

### Final Checklist
- [x] All 3 GSE tables exist in efa_dev_db (gse_learning_objectives, gse_grammar, gse_vocabulary)
- [x] Vocabulary: ≥ 40,000 records across all audience types
- [x] Learning Objectives: > 500 records covering 4 skills × 5 audience types
- [x] Grammar: > 50 records for applicable audience types
- [x] Zero NULL values in critical fields (word, descriptor, grammar_topic, gse_level, cefr_level, audience_type)
- [x] GSE-to-CEFR mapping consistent across all tables
- [x] Existing EVP/EGP data unmodified
- [x] All scraping scripts saved and committed
- [x] Verification report generated with PASS verdicts
