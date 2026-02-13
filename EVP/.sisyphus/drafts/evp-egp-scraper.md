# Draft: EVP & EGP Data Scraping → efa_dev_db

## Requirements (confirmed)
- Scrape EVP (English Vocabulary Profile) data from englishprofile.org
- Scrape EGP (English Grammar Profile) data from englishprofile.org
- Design appropriate database tables in efa_dev_db
- Store all scraped data into PostgreSQL

## Technical Findings

### Website Architecture
- englishprofile.org is built on **Bubble.io** (no-code platform)
- EVP Online and EGP Online are SPAs — all content loaded dynamically via JavaScript
- Static HTML scraping returns empty body — **Playwright required for new site**
- OLD site at `www.englishprofile.org/wordlists/evp` uses server-rendered Joomla CMS
- The NEW site (`englishprofile.org/?menu=evp-online`) uses Bubble.io
- Need to determine which site has the most complete data

### EVP Data Model (from existing scrapers)
Existing scrapers target the OLD site. Data structure:

**Word Preview** (15,696 entries total):
- `baseword`: string (e.g., "fast", "cat")
- `guideword`: string | null (e.g., "ALSO", "SPEAK" — disambiguates word senses)
- `level`: string (A1, A2, B1, B2, C1, C2)
- `partofspeech`: string | null (noun, verb, adjective, etc.)
- `topic`: string | null (animals, arts and media, body and health, etc.)
- `url`: string (e.g., "/british-english/words/detail/817")

**Word Full Data** (adds to preview):
- `pronunciation`: string (IPA notation)
- `word_type`: string
- `senses`: array of WordSense

**WordSense**:
- `definition`: string
- `label`: string
- `dict_example`: string (dictionary example sentence)
- `learner_example`: string (learner corpus example)
- `learner_example_cite`: string (exam/L1 info for learner example)

### EVP Statistics (from impishian/englishprofile-go-scraper, scraped 2024-11-08):
| Level | Count |
|-------|-------|
| A1    | 784   |
| A2    | 1,594 |
| B1    | 2,937 |
| B2    | 4,164 |
| C1    | 2,410 |
| C2    | 3,807 |
| **Total** | **15,696** |

Unique basewords: 9,763 (many words have multiple senses/levels)

### EGP Data Model (from ninja33/EGP repo)
- EGP has **1,239 grammar items** available as Excel file
- Structure includes: super category, sub category, CEFR level, can-do statement, examples
- EGP categories from the website:
  - ADJECTIVES, ADVERBS, CLAUSES, CONJUNCTIONS, DETERMINERS
  - DISCOURSE MARKERS, FOCUS, FUTURE, MODALITY, NEGATION
  - NOUNS, PASSIVES, PAST, PREPOSITIONS, PRESENT
  - PRONOUNS, QUESTIONS, REPORTED SPEECH, VERBS, VARIOUS

### Existing Open-Source Scrapers
1. **Granitosaurus/englishprofile-scraper** (Python, 2022) — targets OLD Joomla site
2. **impishian/englishprofile-go-scraper** (Go, 2024) — also targets OLD site
3. **ninja33/EGP** — has EGP Excel file with 1,239 items

### Database Schema (efa_dev_db)
- PostgreSQL 16.11
- 3 existing tables: `users`, `user_auths`, `courses`
- Naming: snake_case for tables (plural) and columns
- Timestamps: `create_time`, `update_time` (timestamptz, NOT NULL)
- Primary keys: transitioning to UUID (courses uses UUID)
- No existing CEFR/language learning tables
- No custom Postgres ENUM types — uses varchar

## Technical Decisions
- **Scraping approach**: Need to determine if OLD Joomla site still works (simpler) vs NEW Bubble.io site (requires Playwright)
- **EGP data**: Excel file from ninja33/EGP repo may be usable directly
- **Table design**: Follow snake_case, uuid PKs, timestamptz patterns

## Open Questions
1. Should we scrape from the OLD site (simpler HTTP) or NEW Bubble.io site (requires Playwright)?
2. Is the ninja33/EGP Excel file (1,239 items) acceptable, or must we scrape fresh from the new site?
3. Table naming preference? (e.g., `evp_words`, `evp_word_senses`, `egp_grammar_items`)
4. Should CEFR levels be a reference table or varchar column?
5. Should the scraper be a Python script or something else?

## Scope Boundaries
- INCLUDE: EVP data scraping, EGP data scraping, DB table creation, data insertion
- EXCLUDE: Application logic using the data, API endpoints, frontend
