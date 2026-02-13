#!/usr/bin/env python3
"""
Insert GSE Learning Objectives into efa_dev_db.gse_learning_objectives.

Reads 5 audience JSON exports, keeps all per-audience rows (dedup by
descriptor_id + audience_type), extracts GSE/CEFR/skill from nested tags,
populates all required columns, and bulk-inserts via psql COPY.
"""

import json
import subprocess
import sys
import os
import tempfile
from typing import Any

DB_HOST = "111.229.142.51"
DB_PORT = "5432"
DB_NAME = "efa_dev_db"
DB_USER = "myuser"
DB_PASS = "12345678zWD.."

DATA_DIR = os.path.join(
    os.path.dirname(__file__), "..", "data", "exports", "learning_objectives"
)

SOURCE_FILES = [
    ("academic", "gse_lo_academic.json"),
    ("adult_general", "gse_lo_adult_general.json"),
    ("professional", "gse_lo_professional.json"),
    ("young_learners", "gse_lo_young_learners.json"),
    ("pre_primary", "gse_lo_pre_primary.json"),
]

LO_SOURCE_URL = "https://english.com/gse/teacher-toolkit/user/lo"

# GSE numeric -> CEFR band (fallback when tags lack CEFR)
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

COPY_COLUMNS = (
    "descriptor_id, descriptive_id, descriptor, gse, cefr, attribution, "
    "syllabuses, tags, additional_information, payload, "
    "gse_level, cefr_level, skill, audience_type, source_id, source_url"
)


def gse_to_cefr(gse_value: str) -> str:
    """Map numeric GSE score to CEFR band. Returns '' if unparseable."""
    if not gse_value:
        return ""
    try:
        gse_num = int(gse_value)
    except (ValueError, TypeError):
        try:
            gse_num = int(float(gse_value))
        except (ValueError, TypeError):
            return ""
    for low, high, cefr in GSE_CEFR_MAP:
        if low <= gse_num <= high:
            return cefr
    return ""


def extract_gse_value(record: dict[str, Any]) -> str:
    """Extract GSE numeric from nested [{tagTypeId:'GSE', tags:[{tagName:'42'}]}]."""
    gse_raw = record.get("gse", [])
    if isinstance(gse_raw, list):
        for group in gse_raw:
            if isinstance(group, dict) and group.get("tagTypeId") == "GSE":
                tags = group.get("tags", [])
                if tags:
                    return tags[0].get("tagName", "")
    elif isinstance(gse_raw, (str, int, float)):
        return str(gse_raw)
    return ""


def extract_tag_value(record: dict[str, Any], tag_type_id: str) -> str:
    """Extract first tagName for given tagTypeId from record's tags array."""
    for tag_group in record.get("tags", []):
        if tag_group.get("tagTypeId") == tag_type_id:
            tags = tag_group.get("tags", [])
            if tags:
                return tags[0].get("tagName", "")
    return ""


def clean_cefr(raw_cefr: str) -> str:
    """Strip range notation: '<A1 (10-21)' -> '<A1'."""
    if not raw_cefr:
        return ""
    paren_idx = raw_cefr.find("(")
    if paren_idx > 0:
        return raw_cefr[:paren_idx].strip()
    return raw_cefr.strip()


def extract_skill(record: dict[str, Any]) -> str:
    """Extract skill from SKL tags, fallback to communicative categories."""
    skill = extract_tag_value(record, "SKL")
    if skill:
        return skill

    categories = record.get("communicativeCategories") or []
    flattened = []
    for entry in categories:
        if isinstance(entry, list):
            for value in entry:
                if isinstance(value, str) and value.strip():
                    flattened.append(value.strip())
        elif isinstance(entry, str) and entry.strip():
            flattened.append(entry.strip())

    canonical = {"reading", "writing", "speaking", "listening"}
    for value in flattened:
        if value.lower() in canonical:
            return value

    return flattened[-1] if flattened else ""


def sanitize_copy_field(value: Any) -> str:
    """Escape values for psql COPY TEXT format."""
    if value is None:
        return ""
    text = str(value)
    text = text.replace("\\", "\\\\")
    text = text.replace("\t", "\\t")
    text = text.replace("\n", "\\n")
    text = text.replace("\r", "\\r")
    return text


def run_sql(sql: str, capture: bool = True) -> str:
    """Execute SQL via docker psql."""
    cmd = [
        "docker",
        "run",
        "--rm",
        "-e",
        f"PGPASSWORD={DB_PASS}",
        "postgres:16-alpine",
        "psql",
        "-h",
        DB_HOST,
        "-p",
        DB_PORT,
        "-U",
        DB_USER,
        "-d",
        DB_NAME,
        "-c",
        sql,
    ]
    result = subprocess.run(cmd, capture_output=capture, text=True, timeout=60)
    if result.returncode != 0:
        print(f"SQL ERROR: {result.stderr}", file=sys.stderr)
        sys.exit(1)
    return result.stdout if capture else ""


def run_copy(tsv_path: str) -> str:
    """Bulk insert via psql \\copy from a Docker-mounted TSV file."""
    abs_path = os.path.abspath(tsv_path)
    copy_cmd = (
        f"\\copy gse_learning_objectives ({COPY_COLUMNS}) "
        "FROM '/data/import.tsv' WITH (FORMAT text, DELIMITER E'\\t', NULL '')"
    )
    cmd = [
        "docker",
        "run",
        "--rm",
        "-e",
        f"PGPASSWORD={DB_PASS}",
        "-v",
        f"{abs_path}:/data/import.tsv:ro",
        "postgres:16-alpine",
        "psql",
        "-h",
        DB_HOST,
        "-p",
        DB_PORT,
        "-U",
        DB_USER,
        "-d",
        DB_NAME,
        "-c",
        copy_cmd,
    ]
    result = subprocess.run(cmd, capture_output=True, text=True, timeout=120)
    if result.returncode != 0:
        print(f"COPY ERROR: {result.stderr}", file=sys.stderr)
        sys.exit(1)
    return result.stdout


def main():
    print("=== GSE Learning Objectives Insert (audience-aware) ===\n")

    print("1. Rebuilding unique index to audience-aware key...")
    run_sql(
        "ALTER TABLE gse_learning_objectives DROP CONSTRAINT IF EXISTS gse_learning_objectives_descriptor_id_key;"
    )
    run_sql("DROP INDEX IF EXISTS idx_gse_lo_descriptor_id;")
    run_sql(
        "DO $$ "
        "DECLARE idx RECORD; "
        "BEGIN "
        "  FOR idx IN "
        "    SELECT indexname "
        "    FROM pg_indexes "
        "    WHERE schemaname = 'public' "
        "      AND tablename = 'gse_learning_objectives' "
        "      AND indexdef ILIKE 'CREATE UNIQUE INDEX % ON public.gse_learning_objectives USING btree (descriptor_id)' "
        "  LOOP "
        "    EXECUTE format('DROP INDEX IF EXISTS %I', idx.indexname); "
        "  END LOOP; "
        "END $$;"
    )
    run_sql(
        "CREATE UNIQUE INDEX IF NOT EXISTS idx_gse_lo_descriptor_audience "
        "ON gse_learning_objectives (descriptor_id, audience_type);"
    )
    print("   Done.\n")

    print("2. Loading all per-audience records...")
    seen_pairs = set()
    all_records = []
    stats = {}

    for audience, filename in SOURCE_FILES:
        filepath = os.path.join(DATA_DIR, filename)
        with open(filepath) as f:
            data = json.load(f)

        file_count = data["count"]
        added = 0
        skipped = 0

        for rec in data["data"]:
            descriptor_id = rec.get("descriptorId") or ""
            dedup_key = (descriptor_id, audience)
            if dedup_key in seen_pairs:
                skipped += 1
                continue
            seen_pairs.add(dedup_key)
            added += 1

            gse_value = extract_gse_value(rec)
            cefr_raw = extract_tag_value(rec, "CEFR")
            cefr_clean = clean_cefr(cefr_raw) or gse_to_cefr(gse_value)
            skill = extract_skill(rec)
            legacy_cefr = cefr_raw or cefr_clean

            all_records.append(
                {
                    "descriptor_id": descriptor_id,
                    "descriptive_id": rec.get("descriptiveId") or "",
                    "descriptor": rec.get("descriptor") or "",
                    "gse": gse_value,
                    "cefr": legacy_cefr,
                    "attribution": rec.get("attribution") or "",
                    "syllabuses": json.dumps(rec.get("syllabuses") or []),
                    "tags": json.dumps(rec.get("tags") or []),
                    "additional_information": json.dumps(
                        rec.get("additionalInformation") or {}
                    ),
                    "payload": json.dumps(rec),
                    "gse_level": gse_value,
                    "cefr_level": cefr_clean,
                    "skill": skill,
                    "audience_type": audience,
                    "source_id": descriptor_id,
                    "source_url": LO_SOURCE_URL,
                }
            )

        stats[audience] = {"file_count": file_count, "added": added, "skipped": skipped}
        print(
            f"   {audience}: {file_count} in file, {added} added, {skipped} intra-dupes"
        )

    print(f"\n   Total records to insert: {len(all_records)}\n")

    print("3. Clearing existing data...")
    result = run_sql("DELETE FROM gse_learning_objectives;")
    print(f"   {result.strip()}\n")

    print("4. Bulk inserting via COPY...")
    field_order = [
        "descriptor_id",
        "descriptive_id",
        "descriptor",
        "gse",
        "cefr",
        "attribution",
        "syllabuses",
        "tags",
        "additional_information",
        "payload",
        "gse_level",
        "cefr_level",
        "skill",
        "audience_type",
        "source_id",
        "source_url",
    ]
    with tempfile.NamedTemporaryFile(
        mode="w", suffix=".tsv", delete=False, encoding="utf-8"
    ) as tmp:
        tsv_path = tmp.name
        for rec in all_records:
            row = [sanitize_copy_field(rec[f]) for f in field_order]
            tmp.write("\t".join(row) + "\n")

    try:
        copy_result = run_copy(tsv_path)
        print(f"   {copy_result.strip()}\n")
    finally:
        os.unlink(tsv_path)

    print("5. Verification...")

    count_result = run_sql("SELECT count(*) AS total FROM gse_learning_objectives;")
    print(f"   Total count:\n{count_result}")

    audience_counts = run_sql(
        "SELECT audience_type, count(*) AS cnt "
        "FROM gse_learning_objectives GROUP BY audience_type ORDER BY cnt DESC;"
    )
    print(f"   Per audience_type:\n{audience_counts}")

    null_check = run_sql(
        "SELECT "
        "SUM(CASE WHEN descriptor IS NULL OR descriptor = '' THEN 1 ELSE 0 END) AS null_descriptor, "
        "SUM(CASE WHEN gse_level IS NULL OR gse_level = '' THEN 1 ELSE 0 END) AS null_gse_level, "
        "SUM(CASE WHEN cefr_level IS NULL OR cefr_level = '' THEN 1 ELSE 0 END) AS null_cefr_level, "
        "SUM(CASE WHEN audience_type IS NULL OR audience_type = '' THEN 1 ELSE 0 END) AS null_audience, "
        "SUM(CASE WHEN skill IS NULL OR skill = '' THEN 1 ELSE 0 END) AS null_skill, "
        "SUM(CASE WHEN source_id IS NULL OR source_id = '' THEN 1 ELSE 0 END) AS null_source_id "
        "FROM gse_learning_objectives;"
    )
    print(f"   NULL/empty checks:\n{null_check}")

    sample = run_sql(
        "SELECT descriptor_id, gse_level, cefr_level, skill, audience_type, source_id "
        "FROM gse_learning_objectives LIMIT 5;"
    )
    print(f"   Sample rows:\n{sample}")

    print("=== Summary ===")
    print(f"Total records inserted: {len(all_records)}")
    for audience, s in stats.items():
        print(
            f"  {audience}: {s['file_count']} in file, {s['added']} inserted, {s['skipped']} intra-dupes"
        )

    return len(all_records), stats


if __name__ == "__main__":
    total, stats = main()
    sys.exit(0 if total > 500 else 1)
