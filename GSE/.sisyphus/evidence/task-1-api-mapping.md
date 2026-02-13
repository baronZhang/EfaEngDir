# Task 1 - API Recon and Endpoint Mapping

## Scope and Method
- Recon only: static bundle inspection (`user/main.js`), `curl` endpoint probes, Playwright network capture on LO/Grammar/Vocabulary flows.
- No bulk extraction, no DB writes, no plan edits.

## Endpoint Table
| Method | URL | Status | Notes |
|---|---|---:|---|
| GET | `https://english.com/gse/teacher-toolkit/user/api/v1/vocabulary/search?page=1&size=5&query_string=*` | 200 | Working vocabulary endpoint; returns `count` + `data[]`. |
| GET | `https://english.com/gse/teacher-toolkit/user/api/v1/vocabulary/search?page=1&pageSize=5&query_string=*` | 200 | `pageSize` ignored; default page size (10) returned. |
| GET | `https://english.com/gse/teacher-toolkit/user/api/v1/vocabulary/search?page=1&size=50000&query_string=*` | 200 | Maximum accepted observed `size` for successful response. |
| GET | `https://english.com/gse/teacher-toolkit/user/api/v1/vocabulary/search?page=1&size=50001&query_string=*` | 500 | Threshold exceeded; fails above 50000. |
| GET | `https://english.com/gse/teacher-toolkit/user/api/v1/descriptors/search` | 200 (HTML) | Returns SPA HTML shell, not descriptor JSON. |
| POST | `https://english.com/gse/teacher-toolkit/user/api/v1/descriptors/search` with `{}` | 404 | JSON `{"url":"/api/v1/descriptors/search","code":404,...}`. |
| POST | `https://english.com/gse/teacher-toolkit/user/api/v1/descriptors/search` with `{"audience":"GL"}` | 404 | Same not-found JSON response. |
| GET | `https://english.com/gse/teacher-toolkit/user/api/v1/descriptors` | 500 | Backend error with Elastic/common_dna handler message. |
| GET | `https://english.com/gse/teacher-toolkit/user/api/v1/descriptors/list` | 200 | Responds `{"total":0,"data":[]}` in anonymous session. |
| GET | `https://english.com/gse/teacher-toolkit/user/api/v1/descriptors?filters=...` | 200 | Captured in Playwright runtime network for Grammar tab. |

## Minimal Working Requests
- Vocabulary sample request:
  - `curl "https://english.com/gse/teacher-toolkit/user/api/v1/vocabulary/search?page=1&size=5&query_string=*"`
- Grammar/descriptor runtime request (captured from browser, URL-encoded filters):
  - `GET /gse/teacher-toolkit/user/api/v1/descriptors?filters=...&offset=0&q=NOT+(No+corresponding+LOs+currently+published)&search-v2=true&sortBy=...`

## Response Schema (Observed)
### Vocabulary (`/api/v1/vocabulary/search`)
- Top-level: `count` (number), `data` (array)
- Item fields observed: `itemId`, `expression`, `audioFiles`, `thesaurus`, `definition`, `example`, `audience`, `cefr`, `gse`, `grammaticalCategories`, `collos`, `variants`, `topics`, `region`, `expression_bre`

### Descriptors Family
- `GET /api/v1/descriptors/list`: `total`, `data[]` (empty in anonymous run)
- `GET /api/v1/descriptors`: proxy/backend 500 with body containing `no handler found for uri [/common_dna/descriptor/_search] and method [POST]`
- `POST /api/v1/descriptors/search`: 404 in anonymous probe variants
- Runtime UI still calls `GET /api/v1/descriptors?...` during Grammar flow (captured in Playwright network log)

## Audience Values and Behavior
- Runtime vocabulary values present in dataset sample (`size=50000`):
  - `GL`: 34794
  - `SSGL`: 3513
  - `YL`: 3095
- Candidate audience codes from bundle/runtime artifacts: `GL`, `SSGL`, `YL`, `PP`, `AL`, `PL`, `YLGR`
- Probe result: `audience` query param on vocabulary search appears ignored in anonymous requests (count remains 41402 for tested values).

## Pagination and Rate-Limit Recon
- Parameter behavior:
  - `size` controls returned row count.
  - `pageSize` is accepted but not applied on `/vocabulary/search`.
- Max successful observed page size: `50000`.
- First failing observed page size: `50001` (HTTP 500).
- Rapid request check (5 immediate calls, same vocabulary URL): all HTTP 200, no explicit throttling observed.

## Playwright Network Capture Highlights
- Captured toolkit API calls include:
  - `/api/v1/syllabuses`
  - `/api/v1/tags/role/Skill`
  - `/api/v1/communicativeCategories`
  - `/api/v1/businessSkills`, `/api/v1/academicSkills`
  - `/api/v1/grammaticalCategories`
  - `/api/v1/vocabulary/topics`, `/api/v1/vocabulary/grammaticalCategories`
  - `/api/v1/descriptors?...`
  - `/api/v1/resources/search?size=9999&query_string=*&descriptors=...`

## Field Mapping to Planned DB Columns
### `gse_vocabulary`
- `itemId` -> `source_id`
- `expression` -> `word`
- `grammaticalCategories[0]` -> `part_of_speech`
- `gse` -> `gse_level`
- `cefr` -> `cefr_level` (normalize to CEFR band as needed)
- `definition` -> `definition`
- `topics[*][*].description` -> `topic` (flatten/join)
- `audience` -> `audience_type`
- endpoint URL -> `source_url`

### `gse_learning_objectives`
- Runtime descriptor payload needs extraction from UI/export flow because direct POST search probes fail.
- Expected mapping target from descriptor model:
  - `descriptor` -> `descriptor`
  - `gse` -> `gse_level`
  - `cefr` -> `cefr_level`
  - `skill`/skill tag -> `skill`
  - `audience` -> `audience_type`
  - descriptor id field (`descriptiveId` or equivalent) -> `source_id`

### `gse_grammar`
- Runtime Grammar uses descriptors endpoint with grammar-specific filters and resource enrichment.
- Expected mapping target:
  - grammar descriptor/title/category fields -> `grammar_topic` / `sub_topic`
  - can-do/descriptor text -> `can_do_statement`
  - example fields in `additionalInformation` -> `example`
  - `gse`, `cefr`, `audience` -> `gse_level`, `cefr_level`, `audience_type`
  - descriptor id -> `source_id`

## Dataset Strategy Recommendation
- Vocabulary: direct API (`/api/v1/vocabulary/search`) with bounded `size` and pagination.
- Learning Objectives: Playwright export fallback preferred (descriptor POST search probe not usable in anonymous mode).
- Grammar: Playwright export fallback preferred; runtime descriptor GET works via encoded filters but direct reconstruction risk is high.

## Static Bundle Endpoint Recon (from `main.js`)
- Relevant discovered strings include: `api/v1/vocabulary/search`, `api/v1/vocabulary/list`, `api/v1/descriptors/search`, `api/v1/descriptors/list`, `api/v1/download/vocabularyXls`, `api/v1/download/descXls`, `api/v1/download/grammarXls`, `api/v1/resources/search`, `api/v1/syllabuses`, `api/v1/tags/role/:tagRole`, `api/v1/grammaticalCategories`.
