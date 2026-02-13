#!/usr/bin/env python3
"""
Insert GSE Grammar data into the gse_grammar table.

Phase 1: Fetch full grammar datasets from GSE API (existing exports are truncated).
Phase 2: Generate SQL and insert via docker psql.

FIX v2: Audience-aware dedup on (descriptor_id, audience_type).
        Populates ALL required columns: gse_level, cefr_level, grammar_topic,
        can_do_statement, audience_type, source_id, source_url.

Usage:
    python3 scripts/insert_gse_grammar.py
    python3 scripts/insert_gse_grammar.py --sql-only
    python3 scripts/insert_gse_grammar.py --sql-only --stdout
"""

import json
import os
import sys
import subprocess
import time
import urllib.request
import urllib.error
from datetime import datetime, timezone

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
GRAMMAR_DIR = os.path.join(BASE_DIR, "data", "exports", "grammar")
EVIDENCE_DIR = os.path.join(BASE_DIR, ".sisyphus", "evidence")
BATCH_SIZE = 300

API_BASE = "https://english.com/gse/teacher-toolkit/user/api/v1/descriptors"
MAX_RETRIES = 3
RETRY_BACKOFF = 2
REQUEST_DELAY = 2

DB_HOST = "111.229.142.51"
DB_NAME = "efa_dev_db"
DB_USER = "myuser"
DB_PASS = "12345678zWD.."

AUDIENCES = {
    "adult_general": {
        "syllabusId": "54fe84e0070b48b42932d4c3",
        "syllabusName": "GLGR",
        "description": "Grammar",
        "expected_count": 456,
    },
    "academic": {
        "syllabusId": "54fe84a2070b48b42932d4bd",
        "syllabusName": "AL",
        "description": "Academic",
        "expected_count": 1864,
    },
    "professional": {
        "syllabusId": "54fe84b8070b48b42932d4bf",
        "syllabusName": "PL",
        "description": "Professional",
        "expected_count": 1880,
    },
    "young_learners": {
        "syllabusId": "54fe84c5070b48b42932d4c1",
        "syllabusName": "YL",
        "description": "Young Learners",
        "expected_count": 1058,
    },
    "pre_primary": {
        "syllabusId": "614c23a272a17b426c48058d",
        "syllabusName": "PP",
        "description": "Pre-Primary",
        "expected_count": 99,
    },
}

GSE_CEFR_MAP = [
    (10, 21, "<A1"),
    (22, 29, "A1"),
    (30, 35, "A2"),
    (36, 42, "A2+"),
    (43, 50, "B1"),
    (51, 58, "B1+"),
    (59, 66, "B2"),
    (67, 75, "B2+"),
    (76, 84, "C1"),
    (85, 90, "C2"),
]


def normalize_text(value):
    """Normalize text-like values to stripped strings; return None for blanks."""
    if value is None:
        return None
    text = str(value).strip()
    if not text:
        return None
    return text


def first_non_empty(*values):
    """Return first non-empty normalized value."""
    for value in values:
        normalized = normalize_text(value)
        if normalized is not None:
            return normalized
    return None


def normalize_cefr_value(cefr_value):
    """Normalize CEFR tag text (e.g., 'B1 (43-50)' -> 'B1')."""
    raw = normalize_text(cefr_value)
    if raw is None:
        return None
    if "(" in raw:
        raw = raw.split("(", 1)[0].strip()
    return normalize_text(raw)


def gse_to_cefr(gse_value):
    """Map numeric GSE score (10-90) to CEFR level."""
    if gse_value is None:
        return None
    try:
        gse_num = int(str(gse_value).strip())
    except (ValueError, TypeError):
        return None
    for low, high, cefr in GSE_CEFR_MAP:
        if low <= gse_num <= high:
            return cefr
    return None


def extract_gse_value(gse_field):
    """Extract numeric GSE value from the tag-style gse field."""
    if isinstance(gse_field, list):
        for tag_group in gse_field:
            if isinstance(tag_group, dict) and tag_group.get("tagTypeId") == "GSE":
                tags = tag_group.get("tags", [])
                if tags and isinstance(tags, list):
                    for tag in tags:
                        if not isinstance(tag, dict):
                            continue
                        tag_name = first_non_empty(tag.get("tagName"))
                        if tag_name:
                            return tag_name
    if isinstance(gse_field, (str, int)):
        return first_non_empty(gse_field)
    return None


def extract_cefr_from_tags(tags):
    """Extract CEFR value from tags array."""
    if not isinstance(tags, list):
        return None
    for tag_group in tags:
        if isinstance(tag_group, dict) and tag_group.get("tagTypeId") == "CEFR":
            tag_list = tag_group.get("tags", [])
            if tag_list and isinstance(tag_list, list):
                for tag in tag_list:
                    if not isinstance(tag, dict):
                        continue
                    cefr_value = normalize_cefr_value(tag.get("tagName"))
                    if cefr_value:
                        return cefr_value
    return None


def flatten_grammatical_categories(raw_categories):
    """Flatten top-level grammaticalCategories into a pipe-delimited topic string."""
    if isinstance(raw_categories, str):
        return normalize_text(raw_categories)
    if not isinstance(raw_categories, list):
        return None

    flattened = []
    for category in raw_categories:
        if isinstance(category, (list, tuple)):
            parts = []
            for part in category:
                normalized = normalize_text(part)
                if normalized:
                    parts.append(normalized)
            if parts:
                flattened.append(">".join(parts))
            continue

        normalized = normalize_text(category)
        if normalized:
            flattened.append(normalized)

    if not flattened:
        return None
    return "|".join(flattened)


def extract_grammar_topic(item):
    """Extract grammar_topic from additionalInformation['Grammatical Categories'], fallback to descriptor."""
    ai = item.get("additionalInformation")
    if isinstance(ai, dict):
        topic = first_non_empty(
            ai.get("Grammatical Categories"),
            ai.get("Structure"),
            ai.get("Communicative Categories"),
        )
        if topic:
            return topic

    top_level_topic = flatten_grammatical_categories(item.get("grammaticalCategories"))
    if top_level_topic:
        return top_level_topic

    return first_non_empty(item.get("descriptor"), item.get("descriptiveId"), "Unknown")


def build_api_url(audience_config, limit=10000):
    """Build the API URL for fetching grammar descriptors for an audience."""
    import urllib.parse

    filters = {
        "gseRange": {"from": "10", "to": "90", "hideEmpties": True},
        "syllabuses": [
            {
                "syllabusId": audience_config["syllabusId"],
                "syllabusName": audience_config["syllabusName"],
                "description": audience_config["description"],
            }
        ],
        "status": ["published"],
        "searchIn": [
            "descriptor",
            "additionalInformation.Grammatical Categories",
            "additionalInformation.Structure",
            "additionalInformation.Variant terms",
        ],
    }
    sort_by = {"property": "gse", "order": "asc", "urlParamName": "gse"}

    params = {
        "filters": json.dumps(filters),
        "offset": "0",
        "limit": str(limit),
        "search-v2": "true",
        "sortBy": json.dumps(sort_by),
    }
    return f"{API_BASE}?{urllib.parse.urlencode(params)}"


def build_source_url(audience_name, audience_config):
    """Build source_url string identifying the API call for this audience."""
    return f"{API_BASE}?audience={audience_name}&syllabusId={audience_config['syllabusId']}"


def fetch_audience(audience_name, audience_config, retries=MAX_RETRIES):
    """Fetch all grammar data for one audience."""
    url = build_api_url(audience_config, limit=10000)
    attempt = 0
    while attempt <= retries:
        try:
            req = urllib.request.Request(url)
            req.add_header("Accept", "application/json")
            req.add_header("User-Agent", "GSE-GrammarInsert/2.0")
            with urllib.request.urlopen(req, timeout=120) as resp:
                body = resp.read().decode("utf-8")
                data = json.loads(body)
                count = data.get("count", 0)
                items = data.get("data", [])
                print(
                    f"  {audience_name}: HTTP {resp.getcode()}, count={count}, fetched={len(items)}",
                    file=sys.stderr,
                )
                return data
        except Exception as e:
            attempt += 1
            print(
                f"  [RETRY {attempt}/{retries}] {audience_name}: {e}", file=sys.stderr
            )
            if attempt <= retries:
                backoff = REQUEST_DELAY * (RETRY_BACKOFF**attempt)
                time.sleep(backoff)
    print(f"  FATAL: Could not fetch {audience_name}", file=sys.stderr)
    return None


def fetch_all_grammar():
    """Fetch full grammar data for all audiences and save to disk."""
    print("=== Fetching full grammar data from API ===", file=sys.stderr)
    results = {}
    for audience_name, config in AUDIENCES.items():
        data = fetch_audience(audience_name, config)
        if data is None:
            print(f"FATAL: Failed to fetch {audience_name}", file=sys.stderr)
            sys.exit(1)
        outfile = os.path.join(GRAMMAR_DIR, f"gse_grammar_{audience_name}_full.json")
        with open(outfile, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False)
        print(f"  Saved: {outfile}", file=sys.stderr)
        results[audience_name] = data
        time.sleep(REQUEST_DELAY)
    return results


def load_grammar_data(sql_only=False):
    """Load grammar data from full JSON files or fetch if needed."""
    all_items = []
    audience_counts = {}

    for audience_name, config in AUDIENCES.items():
        full_file = os.path.join(GRAMMAR_DIR, f"gse_grammar_{audience_name}_full.json")
        partial_file = os.path.join(GRAMMAR_DIR, f"gse_grammar_{audience_name}.json")

        if os.path.exists(full_file):
            filepath = full_file
        elif os.path.exists(partial_file):
            filepath = partial_file
        else:
            print(f"ERROR: No data file for {audience_name}", file=sys.stderr)
            sys.exit(1)

        with open(filepath, "r", encoding="utf-8") as f:
            data = json.load(f)

        items = data.get("data", [])
        count = data.get("count", 0)
        print(
            f"  {audience_name}: {len(items)} items loaded (API count: {count}) from {os.path.basename(filepath)}",
            file=sys.stderr,
        )

        # Inject audience metadata into each item
        source_url = build_source_url(audience_name, config)
        for item in items:
            item["_source_audience"] = audience_name
            item["_source_url"] = source_url

        all_items.extend(items)
        audience_counts[audience_name] = len(items)

    return all_items, audience_counts


def escape_sql_string(value):
    if value is None:
        return "NULL"
    s = str(value)
    s = s.replace("'", "''")
    s = s.replace("\\", "\\\\")
    return f"'{s}'"


def to_json_sql(value):
    """Use dollar-quoting to safely embed JSON containing quotes/backslashes."""
    if value is None:
        return "NULL"
    json_str = json.dumps(value, ensure_ascii=False)
    tag = _find_safe_dollar_tag(json_str)
    return f"${tag}${json_str}${tag}$"


def _find_safe_dollar_tag(text):
    tag = ""
    while f"${tag}$" in text:
        tag = tag + "x"
    return tag


def process_grammar_item(item):
    """Extract ALL fields (required + legacy) from a grammar item and return a SQL values tuple."""
    descriptor_id_value = first_non_empty(item.get("descriptorId"))
    descriptive_id_value = first_non_empty(item.get("descriptiveId"))
    descriptor_value = first_non_empty(
        item.get("descriptor"), "No grammar descriptor available."
    )

    audience_value = first_non_empty(item.get("_source_audience"))
    source_url_value = first_non_empty(item.get("_source_url"), API_BASE)

    # Legacy fields
    descriptor_id = escape_sql_string(descriptor_id_value)
    descriptive_id = escape_sql_string(descriptive_id_value)
    descriptor = escape_sql_string(descriptor_value)

    # GSE extraction
    gse_raw = item.get("gse")
    gse_value = first_non_empty(extract_gse_value(gse_raw))
    gse_sql = escape_sql_string(gse_value)

    # CEFR: prefer explicit tag, fallback to GSE-derived
    cefr_from_tags = extract_cefr_from_tags(item.get("tags"))
    cefr_value = first_non_empty(cefr_from_tags, gse_to_cefr(gse_value))
    cefr_sql = escape_sql_string(cefr_value)

    # JSONB fields
    syllabuses = to_json_sql(item.get("syllabuses"))
    tags = to_json_sql(item.get("tags"))
    additional_info = to_json_sql(item.get("additionalInformation"))

    # Strip internal metadata before storing payload
    payload_item = {k: v for k, v in item.items() if not k.startswith("_source")}
    payload = to_json_sql(payload_item)

    # --- REQUIRED columns ---
    gse_level = escape_sql_string(gse_value)
    cefr_level = escape_sql_string(cefr_value)
    grammar_topic_value = first_non_empty(
        extract_grammar_topic(item), descriptor_value, descriptive_id_value, "Unknown"
    )
    can_do_statement_value = first_non_empty(
        item.get("descriptor"), grammar_topic_value, "No grammar descriptor available."
    )
    source_id_value = first_non_empty(descriptor_id_value, descriptive_id_value)

    grammar_topic = escape_sql_string(grammar_topic_value)
    can_do_statement = escape_sql_string(can_do_statement_value)
    audience_type = escape_sql_string(audience_value)
    source_id = escape_sql_string(source_id_value)
    source_url = escape_sql_string(source_url_value)

    return (
        f"({gse_level}, {cefr_level}, {grammar_topic}, {can_do_statement}, "
        f"{audience_type}, {source_id}, {source_url}, "
        f"{descriptor_id}, {descriptive_id}, {descriptor}, "
        f"{gse_sql}, {cefr_sql}, "
        f"{syllabuses}::jsonb, {tags}::jsonb, {additional_info}::jsonb, "
        f"{payload}::jsonb)"
    )


def generate_sql(items):
    """Generate the full SQL for inserting grammar data with audience-aware dedup."""
    # Deduplicate by (descriptor_id, audience_type)
    seen = {}
    for item in items:
        did = first_non_empty(item.get("descriptorId"), item.get("descriptiveId"))
        aud = first_non_empty(item.get("_source_audience"), "unknown")
        key = f"{did}|{aud}"
        if did:
            seen[key] = item
        else:
            key = f"__no_id_{len(seen)}__"
            print(
                f"-- WARNING: Item without descriptorId: {item.get('descriptiveId', 'UNKNOWN')}",
                file=sys.stderr,
            )
            seen[key] = item

    deduped = list(seen.values())
    print(
        f"-- Dedup: {len(items)} total -> {len(deduped)} unique by (descriptor_id, audience_type)",
        file=sys.stderr,
    )

    sql_lines = []
    sql_lines.append(
        "-- GSE Grammar Insert Script (v3: audience-aware + required-column-safe)"
    )
    sql_lines.append(f"-- Generated: {datetime.now(timezone.utc).isoformat()}")
    sql_lines.append("")
    sql_lines.append("BEGIN;")
    sql_lines.append("")

    # Rebuild audience-aware uniqueness
    sql_lines.append(
        "-- Drop legacy descriptor_id-only uniqueness constraints if present"
    )
    sql_lines.append("DO $$")
    sql_lines.append("DECLARE")
    sql_lines.append("    con_record RECORD;")
    sql_lines.append("BEGIN")
    sql_lines.append("    FOR con_record IN")
    sql_lines.append("        SELECT conname")
    sql_lines.append("        FROM pg_constraint")
    sql_lines.append("        WHERE conrelid = 'public.gse_grammar'::regclass")
    sql_lines.append("          AND contype = 'u'")
    sql_lines.append(
        "          AND pg_get_constraintdef(oid) ILIKE 'UNIQUE (descriptor_id)%'"
    )
    sql_lines.append(
        "          AND pg_get_constraintdef(oid) NOT ILIKE 'UNIQUE (descriptor_id, audience_type)%'"
    )
    sql_lines.append("    LOOP")
    sql_lines.append(
        "        EXECUTE format('ALTER TABLE public.gse_grammar DROP CONSTRAINT IF EXISTS %I', con_record.conname);"
    )
    sql_lines.append("    END LOOP;")
    sql_lines.append("END $$;")
    sql_lines.append("")

    sql_lines.append("-- Drop legacy descriptor_id-only unique indexes if present")
    sql_lines.append("DO $$")
    sql_lines.append("DECLARE")
    sql_lines.append("    idx_record RECORD;")
    sql_lines.append("BEGIN")
    sql_lines.append("    FOR idx_record IN")
    sql_lines.append("        SELECT indexname")
    sql_lines.append("        FROM pg_indexes")
    sql_lines.append("        WHERE schemaname = 'public'")
    sql_lines.append("          AND tablename = 'gse_grammar'")
    sql_lines.append("          AND indexname <> 'gse_grammar_pkey'")
    sql_lines.append("          AND indexdef ILIKE 'CREATE UNIQUE INDEX%'")
    sql_lines.append("          AND indexdef ILIKE '%(descriptor_id)%'")
    sql_lines.append(
        "          AND indexdef NOT ILIKE '%(descriptor_id, audience_type)%'"
    )
    sql_lines.append("    LOOP")
    sql_lines.append(
        "        EXECUTE format('DROP INDEX IF EXISTS public.%I', idx_record.indexname);"
    )
    sql_lines.append("    END LOOP;")
    sql_lines.append("END $$;")
    sql_lines.append("")

    # Clean slate
    sql_lines.append("-- Clean slate: remove all existing grammar rows")
    sql_lines.append("DELETE FROM gse_grammar;")
    sql_lines.append("")

    sql_lines.append("-- Rebuild audience-aware unique index")
    sql_lines.append("DROP INDEX IF EXISTS idx_gse_grammar_descriptor_audience;")
    sql_lines.append(
        "CREATE UNIQUE INDEX idx_gse_grammar_descriptor_audience "
        "ON gse_grammar (descriptor_id, audience_type);"
    )
    sql_lines.append("")

    insert_cols = (
        "gse_level, cefr_level, grammar_topic, can_do_statement, "
        "audience_type, source_id, source_url, "
        "descriptor_id, descriptive_id, descriptor, "
        "gse, cefr, syllabuses, tags, additional_information, payload"
    )

    total = 0
    for batch_start in range(0, len(deduped), BATCH_SIZE):
        batch = deduped[batch_start : batch_start + BATCH_SIZE]
        values = []
        for item in batch:
            try:
                values.append(process_grammar_item(item))
            except Exception as e:
                print(
                    f"-- ERROR processing {item.get('descriptorId', '?')}: {e}",
                    file=sys.stderr,
                )
                continue

        if values:
            batch_num = batch_start // BATCH_SIZE + 1
            sql_lines.append(f"-- Batch {batch_num}: {len(values)} rows")
            sql_lines.append(f"INSERT INTO gse_grammar ({insert_cols})")
            sql_lines.append("VALUES")
            sql_lines.append(",\n".join(values))
            sql_lines.append("ON CONFLICT (descriptor_id, audience_type) DO UPDATE SET")
            sql_lines.append("    gse_level = EXCLUDED.gse_level,")
            sql_lines.append("    cefr_level = EXCLUDED.cefr_level,")
            sql_lines.append("    grammar_topic = EXCLUDED.grammar_topic,")
            sql_lines.append("    can_do_statement = EXCLUDED.can_do_statement,")
            sql_lines.append("    source_id = EXCLUDED.source_id,")
            sql_lines.append("    source_url = EXCLUDED.source_url,")
            sql_lines.append("    descriptive_id = EXCLUDED.descriptive_id,")
            sql_lines.append("    descriptor = EXCLUDED.descriptor,")
            sql_lines.append("    gse = EXCLUDED.gse,")
            sql_lines.append("    cefr = EXCLUDED.cefr,")
            sql_lines.append("    syllabuses = EXCLUDED.syllabuses,")
            sql_lines.append("    tags = EXCLUDED.tags,")
            sql_lines.append(
                "    additional_information = EXCLUDED.additional_information,"
            )
            sql_lines.append("    payload = EXCLUDED.payload;")
            sql_lines.append("")
            total += len(values)

    sql_lines.append("COMMIT;")
    sql_lines.append("")

    # Verification queries
    sql_lines.append("-- Verification: required column null/empty checks")
    sql_lines.append(
        "SELECT 'total_count' AS metric, count(*)::text AS value FROM gse_grammar"
    )
    sql_lines.append("UNION ALL")
    sql_lines.append(
        "SELECT 'null_or_empty_gse_level', count(*)::text FROM gse_grammar "
        "WHERE gse_level IS NULL OR btrim(gse_level) = ''"
    )
    sql_lines.append("UNION ALL")
    sql_lines.append(
        "SELECT 'null_or_empty_cefr_level', count(*)::text FROM gse_grammar "
        "WHERE cefr_level IS NULL OR btrim(cefr_level) = ''"
    )
    sql_lines.append("UNION ALL")
    sql_lines.append(
        "SELECT 'null_or_empty_grammar_topic', count(*)::text FROM gse_grammar "
        "WHERE grammar_topic IS NULL OR btrim(grammar_topic) = ''"
    )
    sql_lines.append("UNION ALL")
    sql_lines.append(
        "SELECT 'null_or_empty_can_do_statement', count(*)::text FROM gse_grammar "
        "WHERE can_do_statement IS NULL OR btrim(can_do_statement) = ''"
    )
    sql_lines.append("UNION ALL")
    sql_lines.append(
        "SELECT 'null_or_empty_audience_type', count(*)::text FROM gse_grammar "
        "WHERE audience_type IS NULL OR btrim(audience_type) = ''"
    )
    sql_lines.append("UNION ALL")
    sql_lines.append(
        "SELECT 'null_or_empty_source_id', count(*)::text FROM gse_grammar "
        "WHERE source_id IS NULL OR btrim(source_id) = ''"
    )
    sql_lines.append("UNION ALL")
    sql_lines.append(
        "SELECT 'null_or_empty_source_url', count(*)::text FROM gse_grammar "
        "WHERE source_url IS NULL OR btrim(source_url) = ''"
    )
    sql_lines.append("UNION ALL")
    sql_lines.append(
        "SELECT 'null_or_empty_descriptor_id', count(*)::text FROM gse_grammar "
        "WHERE descriptor_id IS NULL OR btrim(descriptor_id) = ''"
    )
    sql_lines.append("UNION ALL")
    sql_lines.append(
        "SELECT 'null_or_empty_descriptor', count(*)::text FROM gse_grammar "
        "WHERE descriptor IS NULL OR btrim(descriptor) = ''"
    )
    sql_lines.append("UNION ALL")
    sql_lines.append(
        "SELECT 'null_or_empty_gse', count(*)::text FROM gse_grammar "
        "WHERE gse IS NULL OR btrim(gse) = ''"
    )
    sql_lines.append("UNION ALL")
    sql_lines.append(
        "SELECT 'null_or_empty_cefr', count(*)::text FROM gse_grammar "
        "WHERE cefr IS NULL OR btrim(cefr) = ''"
    )
    sql_lines.append("UNION ALL")
    sql_lines.append(
        "SELECT 'duplicate_descriptor_audience', count(*)::text FROM "
        "(SELECT descriptor_id, audience_type FROM gse_grammar "
        "GROUP BY descriptor_id, audience_type HAVING count(*) > 1) sub"
    )
    sql_lines.append("UNION ALL")
    sql_lines.append(
        "SELECT 'distinct_audiences', count(DISTINCT audience_type)::text FROM gse_grammar;"
    )
    sql_lines.append("")
    sql_lines.append("-- Per-audience_type row counts")
    sql_lines.append(
        "SELECT 'audience_count_' || audience_type AS metric, count(*)::text AS value "
        "FROM gse_grammar GROUP BY audience_type ORDER BY audience_type;"
    )

    print(f"-- Total rows for insertion: {total}", file=sys.stderr)
    return "\n".join(sql_lines), total, len(deduped)


def run_sql_via_docker(sql_text):
    """Execute SQL via docker psql."""
    print("=== Executing SQL via docker psql ===", file=sys.stderr)
    cmd = [
        "docker",
        "run",
        "--rm",
        "-i",
        "-e",
        f"PGPASSWORD={DB_PASS}",
        "postgres:16-alpine",
        "psql",
        "-h",
        DB_HOST,
        "-U",
        DB_USER,
        "-d",
        DB_NAME,
    ]
    result = subprocess.run(
        cmd,
        input=sql_text,
        capture_output=True,
        text=True,
        timeout=600,
    )
    print(result.stdout, file=sys.stderr)
    if result.stderr:
        print(result.stderr, file=sys.stderr)
    if result.returncode != 0:
        print(f"ERROR: psql returned exit code {result.returncode}", file=sys.stderr)
        sys.exit(1)
    return result.stdout


def main():
    sql_only = "--sql-only" in sys.argv
    to_stdout = "--stdout" in sys.argv

    # Phase 1: Fetch data if needed
    if not sql_only:
        has_full = all(
            os.path.exists(os.path.join(GRAMMAR_DIR, f"gse_grammar_{name}_full.json"))
            for name in AUDIENCES
        )
        if not has_full:
            fetch_all_grammar()
        else:
            print(
                "Full grammar files already exist, skipping fetch.",
                file=sys.stderr,
            )

    # Phase 2: Load and generate SQL
    print("=== Loading grammar data ===", file=sys.stderr)
    all_items, audience_counts = load_grammar_data(sql_only)
    print(f"Total items loaded: {len(all_items)}", file=sys.stderr)
    for aud, cnt in audience_counts.items():
        print(f"  {aud}: {cnt}", file=sys.stderr)

    sql_text, total_rows, unique_count = generate_sql(all_items)

    if to_stdout:
        print(sql_text)
        return

    # Save SQL to file
    sql_file = os.path.join(BASE_DIR, "scripts", "gse_grammar_insert.sql")
    with open(sql_file, "w", encoding="utf-8") as f:
        f.write(sql_text)
    print(f"SQL saved to: {sql_file}", file=sys.stderr)

    if sql_only:
        print(f"SQL-only mode. Run manually or remove --sql-only.", file=sys.stderr)
        return

    # Phase 3: Execute
    output = run_sql_via_docker(sql_text)

    # Phase 4: Evidence
    os.makedirs(EVIDENCE_DIR, exist_ok=True)
    evidence_file = os.path.join(EVIDENCE_DIR, "task-8-grammar-insert-counts.txt")
    now = datetime.now(timezone.utc).isoformat()
    with open(evidence_file, "w", encoding="utf-8") as f:
        f.write(
            f"Task 8: GSE Grammar Insert Evidence (v3 - insertion correctness fix)\n"
        )
        f.write(f"{'=' * 60}\n")
        f.write(f"Generated: {now}\n\n")
        f.write(f"Source Files:\n")
        for aud_name in AUDIENCES:
            full_file = os.path.join(GRAMMAR_DIR, f"gse_grammar_{aud_name}_full.json")
            partial_file = os.path.join(GRAMMAR_DIR, f"gse_grammar_{aud_name}.json")
            used = full_file if os.path.exists(full_file) else partial_file
            f.write(f"  {aud_name}: {os.path.basename(used)}\n")

        f.write(f"\nAudience Counts (items loaded):\n")
        for aud, cnt in audience_counts.items():
            f.write(f"  {aud}: {cnt}\n")
        f.write(f"  TOTAL: {sum(audience_counts.values())}\n")

        f.write(f"\nDedup Result (audience-aware):\n")
        f.write(f"  Raw items: {len(all_items)}\n")
        f.write(f"  Unique by (descriptor_id, audience_type): {unique_count}\n")
        f.write(f"  Rows inserted/upserted: {total_rows}\n")

        f.write(f"\nRequired Column Mapping:\n")
        f.write(f"  gse_level      <- gse tag array tagName\n")
        f.write(f"  cefr_level     <- tags[CEFR] or GSE-derived\n")
        f.write(
            f"  grammar_topic  <- additionalInformation['Grammatical Categories'] or grammaticalCategories or descriptor\n"
        )
        f.write(f"  can_do_statement <- descriptor text (fallback: grammar_topic)\n")
        f.write(f"  audience_type  <- source audience key\n")
        f.write(f"  source_id      <- descriptorId (fallback: descriptiveId)\n")
        f.write(f"  source_url     <- API endpoint URL\n")

        f.write(f"\nDatabase Output:\n")
        f.write(output)

        # Parse verification from output
        metric_values = {}
        audience_db_counts = {}
        if "total_count" in output:
            for line in output.strip().split("\n"):
                line = line.strip()
                if "|" not in line or line.startswith("-") or line.startswith("("):
                    continue

                parts = [p.strip() for p in line.split("|")]
                if len(parts) != 2:
                    continue

                metric, value = parts[0], parts[1]
                if metric in {"metric", "value", "audience_type", "count"}:
                    continue

                if metric.startswith("audience_count_"):
                    audience = metric.replace("audience_count_", "", 1)
                    audience_db_counts[audience] = value
                else:
                    metric_values[metric] = value

        f.write(f"\nVerification:\n")
        f.write(f"  Total rows expected: {unique_count}\n")

        if "total_count" in metric_values:
            f.write(f"  total_count: {metric_values['total_count']}\n")
        if "distinct_audiences" in metric_values:
            f.write(f"  distinct_audiences: {metric_values['distinct_audiences']}\n")
        if "duplicate_descriptor_audience" in metric_values:
            duplicate_value = metric_values["duplicate_descriptor_audience"]
            duplicate_status = (
                "PASS" if duplicate_value == "0" else f"FAIL ({duplicate_value})"
            )
            f.write(
                f"  duplicate_descriptor_audience: {duplicate_value} {duplicate_status}\n"
            )

        null_or_empty_metrics = [
            "null_or_empty_gse_level",
            "null_or_empty_cefr_level",
            "null_or_empty_grammar_topic",
            "null_or_empty_can_do_statement",
            "null_or_empty_audience_type",
            "null_or_empty_source_id",
            "null_or_empty_source_url",
            "null_or_empty_descriptor_id",
            "null_or_empty_descriptor",
            "null_or_empty_gse",
            "null_or_empty_cefr",
        ]
        for metric in null_or_empty_metrics:
            if metric in metric_values:
                value = metric_values[metric]
                status = "PASS" if value == "0" else f"FAIL ({value})"
                f.write(f"  {metric}: {value} {status}\n")

        if audience_db_counts:
            f.write("  Per audience_type counts (database):\n")
            for audience in sorted(audience_db_counts):
                f.write(f"    {audience}: {audience_db_counts[audience]}\n")

    print(f"Evidence saved: {evidence_file}", file=sys.stderr)
    print(f"=== Done ===", file=sys.stderr)


if __name__ == "__main__":
    main()
