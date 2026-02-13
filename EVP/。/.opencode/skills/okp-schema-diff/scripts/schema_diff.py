#!/usr/bin/env python3
"""
OKP Schema Diff Tool
Compare SQL Server database schemas between environments (SIT/UAT/Premain).
Generates Excel report and DDL sync script.
"""

import argparse
import subprocess
import sys
import hashlib
import json
import os
from datetime import datetime

import excel_writer
import sql_queries

ENVIRONMENTS = {}
CREDENTIALS = {}


def load_config(config_path=None):
    """Load configuration from JSON file."""
    global ENVIRONMENTS, CREDENTIALS

    if not config_path:
        base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        config_path = os.path.join(base_dir, "config.json")

    if not os.path.exists(config_path):
        print(f"Warning: Config file not found at {config_path}", file=sys.stderr)
        ENVIRONMENTS.update(
            {
                "SIT": {"server": "10.0.0.1", "port": 51502, "database": "okp2"},
                "UAT": {"server": "10.0.0.1", "port": 51508, "database": "okp"},
                "Premain": {
                    "server": "10.0.0.1",
                    "port": 51508,
                    "database": "okp_2_251025_2",
                },
                "Prod": {
                    "server": "10.0.0.1",
                    "port": 51569,
                    "database": "OKP_PRD",
                    "user": "okp_pool_user",
                    "password": "P@ssw0rd1234567890",
                },
            }
        )
        CREDENTIALS.update(
            {"user": "ReadOnlyAdminOKP0201", "password": "Abcd1234567890"}
        )
        return False

    try:
        with open(config_path, "r", encoding="utf-8") as f:
            config = json.load(f)

        ENVIRONMENTS.update(config.get("environments", {}))
        CREDENTIALS.update(config.get("credentials", {}))
        return True
    except Exception as e:
        print(f"Error loading config: {e}", file=sys.stderr)
        sys.exit(1)


def run_query(env_name, query):
    """Execute SQL query against environment using Docker + sqlcmd."""
    env = ENVIRONMENTS[env_name]
    user = env.get("user", CREDENTIALS["user"])
    password = env.get("password", CREDENTIALS["password"])
    cmd = [
        "docker",
        "run",
        "--rm",
        "--platform",
        "linux/amd64",
        "mcr.microsoft.com/mssql-tools",
        "/opt/mssql-tools/bin/sqlcmd",
        "-S",
        f"{env['server']},{env['port']}",
        "-U",
        user,
        "-P",
        password,
        "-d",
        env["database"],
        "-C",
        "-w",
        "65535",
        "-s",
        "|",
        "-W",
        "-Q",
        query,
    ]
    try:
        result = subprocess.run(cmd, capture_output=True, text=True, timeout=120)
        # print(f"DEBUG: {result.stdout[:500]}")
        if result.returncode != 0:
            print(f"Error querying {env_name}: {result.stderr}", file=sys.stderr)
            return []
        return parse_sqlcmd_output(result.stdout)
    except subprocess.TimeoutExpired:
        print(f"Query timeout for {env_name}", file=sys.stderr)
        return []
    except Exception as e:
        print(f"Docker execution error: {e}", file=sys.stderr)
        return []


def parse_sqlcmd_output(output):
    """Parse sqlcmd pipe-delimited output into list of dicts."""
    lines = [l.strip() for l in output.strip().split("\n") if l.strip()]
    if len(lines) < 2:
        return []

    # Skip header separator line (dashes)
    header_line = lines[0]
    headers = [h.strip() for h in header_line.split("|")]

    results = []
    for line in lines[2:]:  # Skip header and separator
        if line.startswith("(") and "rows affected" in line:
            continue
        values = [v.strip() for v in line.split("|")]
        if len(values) == len(headers):
            results.append(dict(zip(headers, values)))
    return results


def fetch_tables_columns(env):
    return run_query(env, sql_queries.QUERY_TABLES_COLUMNS)


def fetch_indexes(env):
    return run_query(env, sql_queries.QUERY_INDEXES)


def fetch_views(env):
    return run_query(env, sql_queries.QUERY_VIEWS)


def fetch_procedures(env):
    return run_query(env, sql_queries.QUERY_PROCEDURES)


def fetch_functions(env):
    return run_query(env, sql_queries.QUERY_FUNCTIONS)


def fetch_triggers(env):
    return run_query(env, sql_queries.QUERY_TRIGGERS)


def hash_definition(definition):
    """Hash a definition for comparison."""
    if not definition or definition == "NULL":
        return ""
    return hashlib.md5(definition.encode()).hexdigest()


def compare_tables(source_data, target_data, source_env, target_env):
    """Compare tables/columns between environments."""
    source_map = {}
    for row in source_data:
        key = (row.get("TableName", ""), row.get("ColumnName", ""))
        source_map[key] = row

    target_map = {}
    for row in target_data:
        key = (row.get("TableName", ""), row.get("ColumnName", ""))
        target_map[key] = row

    results = []
    all_keys = set(source_map.keys()) | set(target_map.keys())

    for key in sorted(all_keys):
        table_name, col_name = key
        s = source_map.get(key)
        t = target_map.get(key)

        if s and not t:
            diff_type = f"ADDED in {source_env}"
            results.append(
                [
                    table_name,
                    col_name,
                    s.get("DataType", ""),
                    s.get("max_length", ""),
                    s.get("is_nullable", ""),
                    s.get("DefaultValue", ""),
                    "",
                    "",
                    "",
                    "",
                    diff_type,
                ]
            )
        elif t and not s:
            diff_type = f"DELETED (only in {target_env})"
            results.append(
                [
                    table_name,
                    col_name,
                    "",
                    "",
                    "",
                    "",
                    t.get("DataType", ""),
                    t.get("max_length", ""),
                    t.get("is_nullable", ""),
                    t.get("DefaultValue", ""),
                    diff_type,
                ]
            )
        else:
            s_sig = f"{s.get('DataType')}|{s.get('max_length')}|{s.get('is_nullable')}|{s.get('DefaultValue')}"
            t_sig = f"{t.get('DataType')}|{t.get('max_length')}|{t.get('is_nullable')}|{t.get('DefaultValue')}"
            diff_type = "MATCH" if s_sig == t_sig else "CHANGED"
            results.append(
                [
                    table_name,
                    col_name,
                    s.get("DataType", ""),
                    s.get("max_length", ""),
                    s.get("is_nullable", ""),
                    s.get("DefaultValue", ""),
                    t.get("DataType", ""),
                    t.get("max_length", ""),
                    t.get("is_nullable", ""),
                    t.get("DefaultValue", ""),
                    diff_type,
                ]
            )

    headers = [
        "TableName",
        "ColumnName",
        f"{source_env}_DataType",
        f"{source_env}_MaxLen",
        f"{source_env}_Nullable",
        f"{source_env}_Default",
        f"{target_env}_DataType",
        f"{target_env}_MaxLen",
        f"{target_env}_Nullable",
        f"{target_env}_Default",
        "DiffType",
    ]
    return headers, results


def compare_indexes(source_data, target_data, source_env, target_env):
    """Compare indexes between environments."""
    source_map = {}
    for row in source_data:
        key = (
            row.get("TableName", ""),
            row.get("IndexName", ""),
            row.get("ColumnName", ""),
        )
        source_map[key] = row

    target_map = {}
    for row in target_data:
        key = (
            row.get("TableName", ""),
            row.get("IndexName", ""),
            row.get("ColumnName", ""),
        )
        target_map[key] = row

    results = []
    all_keys = set(source_map.keys()) | set(target_map.keys())

    for key in sorted(all_keys):
        table_name, index_name, col_name = key
        s = source_map.get(key)
        t = target_map.get(key)

        if s and not t:
            diff_type = f"ADDED in {source_env}"
            results.append(
                [
                    table_name,
                    index_name,
                    col_name,
                    s.get("type_desc", ""),
                    s.get("is_unique", ""),
                    "",
                    "",
                    diff_type,
                ]
            )
        elif t and not s:
            diff_type = f"DELETED (only in {target_env})"
            results.append(
                [
                    table_name,
                    index_name,
                    col_name,
                    "",
                    "",
                    t.get("type_desc", ""),
                    t.get("is_unique", ""),
                    diff_type,
                ]
            )
        else:
            s_sig = f"{s.get('type_desc')}|{s.get('is_unique')}"
            t_sig = f"{t.get('type_desc')}|{t.get('is_unique')}"
            diff_type = "MATCH" if s_sig == t_sig else "CHANGED"
            results.append(
                [
                    table_name,
                    index_name,
                    col_name,
                    s.get("type_desc", ""),
                    s.get("is_unique", ""),
                    t.get("type_desc", ""),
                    t.get("is_unique", ""),
                    diff_type,
                ]
            )

    headers = [
        "TableName",
        "IndexName",
        "ColumnName",
        f"{source_env}_Type",
        f"{source_env}_Unique",
        f"{target_env}_Type",
        f"{target_env}_Unique",
        "DiffType",
    ]
    return headers, results


def compare_objects_with_definition(
    source_data, target_data, source_env, target_env, name_key
):
    """Generic comparison for views/procedures/functions/triggers."""
    source_map = {row.get(name_key, ""): row for row in source_data}
    target_map = {row.get(name_key, ""): row for row in target_data}

    results = []
    all_keys = set(source_map.keys()) | set(target_map.keys())

    for key in sorted(all_keys):
        s = source_map.get(key)
        t = target_map.get(key)

        if s and not t:
            diff_type = f"ADDED in {source_env}"
            results.append([key, diff_type, s.get("Definition", "")[:500], ""])
        elif t and not s:
            diff_type = f"DELETED (only in {target_env})"
            results.append([key, diff_type, "", t.get("Definition", "")[:500]])
        else:
            s_hash = hash_definition(s.get("Definition", ""))
            t_hash = hash_definition(t.get("Definition", ""))
            diff_type = "MATCH" if s_hash == t_hash else "CHANGED"
            results.append(
                [
                    key,
                    diff_type,
                    s.get("Definition", "")[:500],
                    t.get("Definition", "")[:500],
                ]
            )

    headers = [
        name_key,
        "DiffType",
        f"{source_env}_Definition",
        f"{target_env}_Definition",
    ]
    return headers, results


def generate_ddl_script(diff_results, source_env, target_env):
    """Generate DDL sync script from diff results."""
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    lines = [
        "/*",
        "=" * 70,
        "WARNING: AUTO-GENERATED SCHEMA SYNC SCRIPT",
        "=" * 70,
        f"Generated: {timestamp}",
        f"Source: {source_env}",
        f"Target: {target_env}",
        "",
        "REVIEW CAREFULLY BEFORE EXECUTION!",
        "DROP statements are COMMENTED OUT for safety.",
        "=" * 70,
        "*/",
        "",
        "-- BEGIN SYNC SCRIPT",
        "",
    ]

    # Tables/Columns
    tables_headers, tables_data = diff_results.get("Tables", ([], []))
    added_tables = set()
    for row in tables_data:
        table_name = row[0]
        diff_type = row[-1]
        if f"ADDED in {source_env}" in diff_type:
            added_tables.add(table_name)
        elif f"DELETED" in diff_type and table_name not in added_tables:
            lines.append(f"-- DROP TABLE [dbo].[{table_name}]; -- COMMENTED FOR SAFETY")

    for table in sorted(added_tables):
        lines.append(
            f"-- TODO: CREATE TABLE [dbo].[{table}] - Review source schema for definition"
        )

    lines.append("")

    # Indexes
    idx_headers, idx_data = diff_results.get("Indexes", ([], []))
    for row in idx_data:
        table_name, index_name = row[0], row[1]
        diff_type = row[-1]
        if f"DELETED" in diff_type:
            lines.append(
                f"-- DROP INDEX [{index_name}] ON [dbo].[{table_name}]; -- COMMENTED FOR SAFETY"
            )
        elif f"ADDED in {source_env}" in diff_type:
            lines.append(
                f"-- TODO: CREATE INDEX [{index_name}] ON [dbo].[{table_name}] - Review source for definition"
            )

    lines.append("")

    # Views
    view_headers, view_data = diff_results.get("Views", ([], []))
    for row in view_data:
        view_name, diff_type = row[0], row[1]
        if f"DELETED" in diff_type:
            lines.append(f"-- DROP VIEW [dbo].[{view_name}]; -- COMMENTED FOR SAFETY")
        elif f"ADDED in {source_env}" in diff_type or "CHANGED" in diff_type:
            lines.append(
                f"-- TODO: CREATE OR ALTER VIEW [dbo].[{view_name}] - Review source for definition"
            )

    lines.append("")

    # Procedures
    proc_headers, proc_data = diff_results.get("Procedures", ([], []))
    for row in proc_data:
        proc_name, diff_type = row[0], row[1]
        if f"DELETED" in diff_type:
            lines.append(
                f"-- DROP PROCEDURE [dbo].[{proc_name}]; -- COMMENTED FOR SAFETY"
            )
        elif f"ADDED in {source_env}" in diff_type or "CHANGED" in diff_type:
            lines.append(
                f"-- TODO: CREATE OR ALTER PROCEDURE [dbo].[{proc_name}] - Review source for definition"
            )

    lines.append("")

    # Functions
    func_headers, func_data = diff_results.get("Functions", ([], []))
    for row in func_data:
        func_name, diff_type = row[0], row[1]
        if f"DELETED" in diff_type:
            lines.append(
                f"-- DROP FUNCTION [dbo].[{func_name}]; -- COMMENTED FOR SAFETY"
            )
        elif f"ADDED in {source_env}" in diff_type or "CHANGED" in diff_type:
            lines.append(
                f"-- TODO: CREATE OR ALTER FUNCTION [dbo].[{func_name}] - Review source for definition"
            )

    lines.append("")

    # Triggers
    trig_headers, trig_data = diff_results.get("Triggers", ([], []))
    for row in trig_data:
        trig_name, diff_type = row[0], row[1]
        if f"DELETED" in diff_type:
            lines.append(
                f"-- DROP TRIGGER [dbo].[{trig_name}]; -- COMMENTED FOR SAFETY"
            )
        elif f"ADDED in {source_env}" in diff_type or "CHANGED" in diff_type:
            lines.append(
                f"-- TODO: CREATE OR ALTER TRIGGER [dbo].[{trig_name}] - Review source for definition"
            )

    lines.append("")
    lines.append("-- END SYNC SCRIPT")

    return "\n".join(lines)


def main():
    parser = argparse.ArgumentParser(
        description="Compare OKP SQL Server schemas between environments.",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  %(prog)s SIT UAT
  %(prog)s UAT Premain --output my_diff
  %(prog)s SIT Premain --excel-only
        """,
    )
    parser.add_argument(
        "source", choices=["SIT", "UAT", "Premain", "Prod"], help="Source environment"
    )
    parser.add_argument(
        "target", choices=["SIT", "UAT", "Premain", "Prod"], help="Target environment"
    )
    parser.add_argument(
        "--output",
        "-o",
        default=None,
        help="Output filename prefix (default: schema_diff_SOURCE_TARGET)",
    )
    parser.add_argument(
        "--excel-only",
        action="store_true",
        help="Generate Excel report only, skip DDL script",
    )
    parser.add_argument(
        "--ddl-only",
        action="store_true",
        help="Generate DDL script only, skip Excel report",
    )
    parser.add_argument(
        "--config",
        default=None,
        help="Path to configuration JSON file (default: config.json in skill root)",
    )

    args = parser.parse_args()

    load_config(args.config)

    if args.source == args.target:
        print(
            "Error: Source and target environments must be different.", file=sys.stderr
        )
        sys.exit(1)

    output_prefix = args.output or f"schema_diff_{args.source}_{args.target}"

    print(f"Comparing {args.source} -> {args.target}...")

    # Fetch metadata
    print("Fetching tables/columns...")
    source_tables = fetch_tables_columns(args.source)
    target_tables = fetch_tables_columns(args.target)

    print("Fetching indexes...")
    source_indexes = fetch_indexes(args.source)
    target_indexes = fetch_indexes(args.target)

    print("Fetching views...")
    source_views = fetch_views(args.source)
    target_views = fetch_views(args.target)

    print("Fetching procedures...")
    source_procs = fetch_procedures(args.source)
    target_procs = fetch_procedures(args.target)

    print("Fetching functions...")
    source_funcs = fetch_functions(args.source)
    target_funcs = fetch_functions(args.target)

    print("Fetching triggers...")
    source_triggers = fetch_triggers(args.source)
    target_triggers = fetch_triggers(args.target)

    # Compare
    print("Comparing schemas...")
    diff_results = {}

    diff_results["Tables"] = compare_tables(
        source_tables, target_tables, args.source, args.target
    )
    diff_results["Indexes"] = compare_indexes(
        source_indexes, target_indexes, args.source, args.target
    )
    diff_results["Views"] = compare_objects_with_definition(
        source_views, target_views, args.source, args.target, "ViewName"
    )
    diff_results["Procedures"] = compare_objects_with_definition(
        source_procs, target_procs, args.source, args.target, "ProcedureName"
    )
    diff_results["Functions"] = compare_objects_with_definition(
        source_funcs, target_funcs, args.source, args.target, "FunctionName"
    )
    diff_results["Triggers"] = compare_objects_with_definition(
        source_triggers, target_triggers, args.source, args.target, "TriggerName"
    )

    # Generate outputs
    if not args.ddl_only:
        print("Generating Excel report...")
        wb = excel_writer.create_workbook()

        # 1. Tables sheet - table-level comparison
        source_table_names = list(set(row.get("TableName") for row in source_tables))
        target_table_names = list(set(row.get("TableName") for row in target_tables))
        common_tables = excel_writer.add_tables_sheet(
            wb, args.source, args.target, source_table_names, target_table_names
        )

        # 2. Columns sheet - column-level comparison (only for common tables)
        excel_writer.add_columns_sheet(
            wb, args.source, args.target, source_tables, target_tables, common_tables
        )

        # 3. Other sheets (Indexes, Views, etc.) - keep using add_diff_sheet
        for sheet_name in ["Indexes", "Views", "Procedures", "Functions", "Triggers"]:
            headers, data = diff_results[sheet_name]
            diff_col_idx = len(headers) - 1 if headers else 0
            excel_writer.add_diff_sheet(wb, sheet_name, headers, data, diff_col_idx)

        excel_file = f"{output_prefix}.xlsx"
        excel_writer.save_workbook(wb, excel_file)
        print(f"Excel report saved: {excel_file}")

    if not args.excel_only:
        print("Generating DDL sync script...")
        ddl_script = generate_ddl_script(diff_results, args.source, args.target)
        ddl_file = f"{output_prefix}.sql"
        with open(ddl_file, "w") as f:
            f.write(ddl_script)
        print(f"DDL script saved: {ddl_file}")

    print("Done.")


if __name__ == "__main__":
    main()
