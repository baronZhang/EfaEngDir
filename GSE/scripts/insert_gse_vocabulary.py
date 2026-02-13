#!/usr/bin/env python3
"""
Insert GSE Vocabulary data from JSON files into gse_vocabulary table.

Uses COPY-based approach via staging temp table for reliable escaping.

Usage:
    python3 scripts/insert_gse_vocabulary.py | docker run -i --rm \\
      -e PGPASSWORD='12345678zWD..' postgres:16-alpine \\
      psql -h 111.229.142.51 -U myuser -d efa_dev_db
"""

import json
import glob
import os
import sys
import re

DATA_DIR = os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data"
)
FILE_PATTERN = os.path.join(DATA_DIR, "gse_vocabulary_page_*.json")
STAGING = "gse_vocab_staging"
SOURCE_URL = "https://english.com/gse/teacher-toolkit/user/api/v1/vocabulary/search"


def sanitize_copy_field(val):
    """Escape for COPY TEXT format: backslash-escape tabs, newlines, backslashes."""
    if val is None:
        return "\\N"
    s = str(val)
    s = s.replace("\\", "\\\\")
    s = s.replace("\t", "\\t")
    s = s.replace("\n", "\\n")
    s = s.replace("\r", "\\r")
    return s


def flatten_topics(topics_array):
    if not topics_array:
        return ""
    descriptions = []
    for path in topics_array:
        if not path:
            continue
        deepest = max(path, key=lambda x: int(x.get("level", "0")), default=None)
        if deepest and deepest.get("description"):
            descriptions.append(deepest["description"])
    seen = []
    for d in descriptions:
        if d not in seen:
            seen.append(d)
    return "; ".join(seen)


def extract_part_of_speech(gram_cats):
    if gram_cats and len(gram_cats) > 0:
        return str(gram_cats[0])
    return ""


def map_gse_to_cefr(gse_val):
    """Map numeric GSE level to canonical CEFR bands."""
    try:
        # Extract digits to handle suffixes like '15*'
        digits = re.sub(r"[^0-9]", "", str(gse_val))
        if not digits:
            return ""
        val = int(digits)
    except (ValueError, TypeError):
        return ""
    if 10 <= val <= 21:
        return "<A1"
    if 22 <= val <= 29:
        return "A1"
    if 30 <= val <= 35:
        return "A2"
    if 36 <= val <= 42:
        return "A2+"
    if 43 <= val <= 50:
        return "B1"
    if 51 <= val <= 58:
        return "B1+"
    if 59 <= val <= 66:
        return "B2"
    if 67 <= val <= 75:
        return "B2+"
    if 76 <= val <= 84:
        return "C1"
    if 85 <= val <= 90:
        return "C2"
    return ""


def generate_sql():
    files = sorted(glob.glob(FILE_PATTERN))
    if not files:
        print(f"ERROR: No files found matching {FILE_PATTERN}", file=sys.stderr)
        sys.exit(1)

    print(f"-- Found {len(files)} data files", file=sys.stderr)

    all_items = []
    for filepath in files:
        filename = os.path.basename(filepath)
        with open(filepath, "r", encoding="utf-8") as f:
            data = json.load(f)
        items = data.get("data", [])
        all_items.extend(items)
        print(f"-- {filename}: {len(items)} items", file=sys.stderr)

    print(f"-- Total loaded: {len(all_items)}", file=sys.stderr)

    seen = {}
    for item in all_items:
        item_id = item.get("itemId")
        if item_id:
            seen[item_id] = item
        else:
            print(
                f"-- WARNING: no itemId: {item.get('expression', '?')}", file=sys.stderr
            )
            seen[f"__no_id_{len(seen)}__"] = item

    deduped = list(seen.values())
    print(f"-- After dedup: {len(deduped)} unique items", file=sys.stderr)

    print(
        "CREATE UNIQUE INDEX IF NOT EXISTS idx_gse_vocabulary_item_id ON gse_vocabulary (item_id);"
    )
    print()
    print(f"DROP TABLE IF EXISTS {STAGING};")
    print(f"CREATE TEMP TABLE {STAGING} (")
    print("    item_id TEXT, expression TEXT, definition TEXT,")
    print("    gse TEXT, cefr TEXT, audience TEXT,")
    print("    grammatical_categories TEXT, topics TEXT, payload TEXT,")
    print("    word TEXT, part_of_speech TEXT, gse_level TEXT,")
    print("    cefr_level TEXT, topic TEXT, audience_type TEXT,")
    print("    source_id TEXT, source_url TEXT")
    print(");")
    print()

    print(f"COPY {STAGING} FROM STDIN;")
    for item in deduped:
        gram_cats = item.get("grammaticalCategories", [])
        cols = [
            sanitize_copy_field(item.get("itemId", "")),
            sanitize_copy_field(item.get("expression", "")),
            sanitize_copy_field(item.get("definition", "")),
            sanitize_copy_field(item.get("gse", "")),
            sanitize_copy_field(item.get("cefr", "")),
            sanitize_copy_field(item.get("audience", "")),
            sanitize_copy_field(json.dumps(gram_cats, ensure_ascii=False)),
            sanitize_copy_field(json.dumps(item.get("topics", []), ensure_ascii=False)),
            sanitize_copy_field(json.dumps(item, ensure_ascii=False)),
            sanitize_copy_field(item.get("expression", "")),
            sanitize_copy_field(extract_part_of_speech(gram_cats)),
            sanitize_copy_field(item.get("gse", "")),
            sanitize_copy_field(map_gse_to_cefr(item.get("gse", ""))),
            sanitize_copy_field(flatten_topics(item.get("topics", []))),
            sanitize_copy_field(item.get("audience", "")),
            sanitize_copy_field(item.get("itemId", "")),
            sanitize_copy_field(SOURCE_URL),
        ]
        print("\t".join(cols))
    print("\\.")
    print()

    print("BEGIN;")
    print(
        "INSERT INTO gse_vocabulary (item_id, expression, definition, gse, cefr, audience, grammatical_categories, topics, payload, word, part_of_speech, gse_level, cefr_level, topic, audience_type, source_id, source_url)"
    )
    print(f"SELECT item_id, expression, definition, gse, cefr, audience,")
    print(f"       grammatical_categories::jsonb, topics::jsonb, payload::jsonb,")
    print(
        f"       word, part_of_speech, gse_level, cefr_level, topic, audience_type, source_id, source_url"
    )
    print(f"FROM {STAGING}")
    print("ON CONFLICT (item_id) DO UPDATE SET")
    print("    expression = EXCLUDED.expression,")
    print("    definition = EXCLUDED.definition,")
    print("    gse = EXCLUDED.gse,")
    print("    cefr = EXCLUDED.cefr,")
    print("    audience = EXCLUDED.audience,")
    print("    grammatical_categories = EXCLUDED.grammatical_categories,")
    print("    topics = EXCLUDED.topics,")
    print("    payload = EXCLUDED.payload,")
    print("    word = EXCLUDED.word,")
    print("    part_of_speech = EXCLUDED.part_of_speech,")
    print("    gse_level = EXCLUDED.gse_level,")
    print("    cefr_level = EXCLUDED.cefr_level,")
    print("    topic = EXCLUDED.topic,")
    print("    audience_type = EXCLUDED.audience_type,")
    print("    source_id = EXCLUDED.source_id,")
    print("    source_url = EXCLUDED.source_url;")
    print("COMMIT;")
    print()

    print(f"DROP TABLE IF EXISTS {STAGING};")
    print()

    print("SELECT 'total_count' AS metric, count(*)::text AS value FROM gse_vocabulary")
    print("UNION ALL")
    print(
        "SELECT 'null_item_id', count(*)::text FROM gse_vocabulary WHERE item_id IS NULL"
    )
    print("UNION ALL")
    print(
        "SELECT 'null_expression', count(*)::text FROM gse_vocabulary WHERE expression IS NULL"
    )
    print("UNION ALL")
    print(
        "SELECT 'null_definition', count(*)::text FROM gse_vocabulary WHERE definition IS NULL"
    )
    print("UNION ALL")
    print(
        "SELECT 'null_word', count(*)::text FROM gse_vocabulary WHERE word IS NULL OR word = ''"
    )
    print("UNION ALL")
    print(
        "SELECT 'null_audience_type', count(*)::text FROM gse_vocabulary WHERE audience_type IS NULL OR audience_type = ''"
    )
    print("UNION ALL")
    print(
        "SELECT 'null_gse_level', count(*)::text FROM gse_vocabulary WHERE gse_level IS NULL OR gse_level = ''"
    )
    print("UNION ALL")
    print(
        "SELECT 'null_cefr_level', count(*)::text FROM gse_vocabulary WHERE cefr_level IS NULL OR cefr_level = ''"
    )
    print("UNION ALL")
    print(
        "SELECT 'null_source_id', count(*)::text FROM gse_vocabulary WHERE source_id IS NULL OR source_id = ''"
    )
    print("UNION ALL")
    print(
        "SELECT 'null_source_url', count(*)::text FROM gse_vocabulary WHERE source_url IS NULL OR source_url = ''"
    )
    print("UNION ALL")
    print(
        "SELECT 'null_part_of_speech', count(*)::text FROM gse_vocabulary WHERE part_of_speech IS NULL OR part_of_speech = ''"
    )
    print("UNION ALL")
    print(
        "SELECT 'null_topic', count(*)::text FROM gse_vocabulary WHERE topic IS NULL OR topic = ''"
    )
    print("UNION ALL")
    print(
        "SELECT 'distinct_audiences', string_agg(DISTINCT audience_type, ', ') FROM gse_vocabulary"
    )
    print("UNION ALL")
    print(
        "SELECT 'duplicate_item_ids', count(*)::text FROM (SELECT item_id FROM gse_vocabulary GROUP BY item_id HAVING count(*) > 1) sub;"
    )

    print(f"-- Done: {len(deduped)} rows processed", file=sys.stderr)


if __name__ == "__main__":
    generate_sql()
