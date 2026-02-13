#!/usr/bin/env python3
"""
OKP Data Diff Tool
Compare table data between SQL Server environments (SIT/UAT/Premain).
Generates Excel report with colored row diffs.
"""

import argparse
import subprocess
import sys
import json
import os

import excel_writer

ENVIRONMENTS = {}
CREDENTIALS = {}
EXCLUDED_TYPES = [
    "text",
    "ntext",
    "image",
    "varbinary",
    "binary",
    "xml",
    "geography",
    "geometry",
    "hierarchyid",
]


def load_config(config_path=None):
    """Load configuration from JSON file."""
    global ENVIRONMENTS, CREDENTIALS, EXCLUDED_TYPES

    if not config_path:
        # Default to config.json in the parent directory of scripts/ (i.e., skill root)
        base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        config_path = os.path.join(base_dir, "config.json")

    if not os.path.exists(config_path):
        print(f"Warning: Config file not found at {config_path}", file=sys.stderr)
        # Use hardcoded defaults if config is missing (fallback)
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

        if "excluded_types" in config:
            EXCLUDED_TYPES = list(config["excluded_types"])

        return True
    except Exception as e:
        print(f"Error loading config: {e}", file=sys.stderr)
        sys.exit(1)


ROW_LIMIT_WARNING = 100000
ROW_LIMIT_ABORT = 1000000


def run_query(env_name, query, timeout=120):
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
        result = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)
        if result.returncode != 0:
            print(f"Error querying {env_name}: {result.stderr}", file=sys.stderr)
            return None
        return result.stdout
    except subprocess.TimeoutExpired:
        print(f"Query timeout for {env_name}", file=sys.stderr)
        return None
    except Exception as e:
        print(f"Docker execution error: {e}", file=sys.stderr)
        return None


def parse_sqlcmd_output(output):
    """Parse sqlcmd pipe-delimited output into list of dicts."""
    if not output:
        return []
    lines = [l.strip() for l in output.strip().split("\n") if l.strip()]
    if len(lines) < 2:
        return []

    header_line = lines[0]
    headers = [h.strip() for h in header_line.split("|")]

    results = []
    for line in lines[2:]:
        if line.startswith("(") and "rows affected" in line:
            continue
        values = [v.strip() for v in line.split("|")]
        if len(values) == len(headers):
            results.append(dict(zip(headers, values)))
    return results


def get_row_count(env_name, table_name):
    """Get row count for table. Returns count or None on error."""
    query = f"SELECT COUNT(*) AS cnt FROM [{table_name}]"
    output = run_query(env_name, query)
    if not output:
        return None
    rows = parse_sqlcmd_output(output)
    if rows:
        try:
            return int(rows[0].get("cnt", 0))
        except (ValueError, TypeError):
            return None
    return None


def get_table_columns(env_name, table_name):
    """Get column names and types, excluding BLOB/TEXT types."""
    query = f"""
SELECT c.name AS ColumnName, t.name AS TypeName
FROM sys.columns c
JOIN sys.types t ON c.user_type_id = t.user_type_id
JOIN sys.tables tbl ON c.object_id = tbl.object_id
JOIN sys.schemas s ON tbl.schema_id = s.schema_id
WHERE s.name = 'dbo' AND tbl.name = '{table_name}'
ORDER BY c.column_id
"""
    output = run_query(env_name, query)
    if not output:
        return []
    rows = parse_sqlcmd_output(output)
    columns = []
    for row in rows:
        col_name = row.get("ColumnName", "")
        type_name = row.get("TypeName", "").lower()
        if not any(excluded in type_name for excluded in EXCLUDED_TYPES):
            columns.append(col_name)
    return columns


def fetch_data(env_name, table_name, key_columns, data_columns):
    """Fetch data from table with specified columns."""
    all_columns = list(dict.fromkeys(key_columns + data_columns))
    col_list = ", ".join([f"[{c}]" for c in all_columns])
    query = f"SELECT {col_list} FROM [{table_name}]"
    output = run_query(env_name, query, timeout=300)
    if not output:
        return []
    return parse_sqlcmd_output(output)


def build_row_key(row, key_columns):
    """Build composite key tuple from row."""
    return tuple(row.get(k, "") for k in key_columns)


def compare_data(
    source_data, target_data, key_columns, data_columns, source_env, target_env
):
    """Compare data between source and target. Returns (key_columns, compare_cols, results)."""
    source_map = {build_row_key(row, key_columns): row for row in source_data}
    target_map = {build_row_key(row, key_columns): row for row in target_data}

    all_keys = set(source_map.keys()) | set(target_map.keys())
    compare_cols = [c for c in data_columns if c not in key_columns]
    results = []

    for key in sorted(all_keys, key=lambda x: tuple(str(v) for v in x)):
        s = source_map.get(key)
        t = target_map.get(key)

        if s and not t:
            status = "ADDED"
        elif t and not s:
            status = "DELETED"
        else:
            source_vals = [s.get(c, "") for c in compare_cols]
            target_vals = [t.get(c, "") for c in compare_cols]
            status = "CHANGED" if source_vals != target_vals else "UNCHANGED"

        results.append({"keys": list(key), "source": s, "target": t, "status": status})

    return key_columns, compare_cols, results


def main():
    parser = argparse.ArgumentParser(
        description="Compare OKP table data between environments.",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  %(prog)s --source-env SIT --target-env UAT --table Users --key Id
  %(prog)s --source-env UAT --target-env Premain --table Orders --key OrderId,LineId --columns Status,Amount
  %(prog)s --source-env SIT --target-env UAT --table Config --key Key --output config_diff.xlsx
        """,
    )
    parser.add_argument(
        "--source-env",
        choices=["SIT", "UAT", "Premain", "Prod"],
        required=True,
        help="Source environment",
    )
    parser.add_argument(
        "--target-env",
        choices=["SIT", "UAT", "Premain", "Prod"],
        required=True,
        help="Target environment",
    )
    parser.add_argument(
        "--table",
        required=True,
        help="Table name to compare",
    )
    parser.add_argument(
        "--key",
        required=True,
        help="Primary key column(s), comma-separated for composite keys",
    )
    parser.add_argument(
        "--columns",
        default=None,
        help="Columns to compare (comma-separated). If not specified, all non-BLOB columns are compared.",
    )
    parser.add_argument(
        "--output",
        "-o",
        default=None,
        help="Output Excel filename (default: data_diff_TABLE_SOURCE_TARGET.xlsx)",
    )
    parser.add_argument(
        "--config",
        default=None,
        help="Path to configuration JSON file (default: config.json in skill root)",
    )

    args = parser.parse_args()

    load_config(args.config)

    if args.source_env == args.target_env:
        print(
            "Error: Source and target environments must be different.", file=sys.stderr
        )
        sys.exit(1)

    table_name = args.table
    key_columns = [k.strip() for k in args.key.split(",")]

    print(f"Comparing table [{table_name}]: {args.source_env} -> {args.target_env}")
    print("Checking row counts...")
    source_count = get_row_count(args.source_env, table_name)
    target_count = get_row_count(args.target_env, table_name)

    if source_count is None or target_count is None:
        print(
            "Error: Failed to get row counts. Check table name and connectivity.",
            file=sys.stderr,
        )
        sys.exit(1)

    print(f"  {args.source_env}: {source_count:,} rows")
    print(f"  {args.target_env}: {target_count:,} rows")

    max_count = max(source_count, target_count)
    if max_count > ROW_LIMIT_ABORT:
        print(
            f"ERROR: Row count ({max_count:,}) exceeds limit of {ROW_LIMIT_ABORT:,}. Aborting.",
            file=sys.stderr,
        )
        sys.exit(1)
    elif max_count > ROW_LIMIT_WARNING:
        print(
            f"WARNING: Large table ({max_count:,} rows). This may take a while.",
            file=sys.stderr,
        )

    print("Fetching column metadata...")
    source_columns = get_table_columns(args.source_env, table_name)
    target_columns = get_table_columns(args.target_env, table_name)

    if not source_columns:
        print(
            f"Error: Could not get columns for table [{table_name}] in {args.source_env}",
            file=sys.stderr,
        )
        sys.exit(1)
    if not target_columns:
        print(
            f"Error: Could not get columns for table [{table_name}] in {args.target_env}",
            file=sys.stderr,
        )
        sys.exit(1)

    for k in key_columns:
        if k not in source_columns:
            print(
                f"Error: Key column [{k}] not found in {args.source_env}",
                file=sys.stderr,
            )
            sys.exit(1)
        if k not in target_columns:
            print(
                f"Error: Key column [{k}] not found in {args.target_env}",
                file=sys.stderr,
            )
            sys.exit(1)

    if args.columns:
        data_columns = [c.strip() for c in args.columns.split(",")]
        for c in data_columns:
            if c not in source_columns:
                print(
                    f"Error: Column [{c}] not found or is excluded type in {args.source_env}",
                    file=sys.stderr,
                )
                sys.exit(1)
            if c not in target_columns:
                print(
                    f"Error: Column [{c}] not found or is excluded type in {args.target_env}",
                    file=sys.stderr,
                )
                sys.exit(1)
    else:
        common_columns = [c for c in source_columns if c in target_columns]
        data_columns = common_columns

    print(f"Key columns: {key_columns}")
    print(f"Data columns: {len(data_columns)} columns")

    print(f"Fetching data from {args.source_env}...")
    source_data = fetch_data(args.source_env, table_name, key_columns, data_columns)
    print(f"  Retrieved {len(source_data)} rows")

    print(f"Fetching data from {args.target_env}...")
    target_data = fetch_data(args.target_env, table_name, key_columns, data_columns)
    print(f"  Retrieved {len(target_data)} rows")

    if not source_data and not target_data:
        print("Warning: No data retrieved from either environment.", file=sys.stderr)

    print("Comparing data...")
    key_columns, compare_columns, results = compare_data(
        source_data,
        target_data,
        key_columns,
        data_columns,
        args.source_env,
        args.target_env,
    )

    added = sum(1 for r in results if r["status"] == "ADDED")
    deleted = sum(1 for r in results if r["status"] == "DELETED")
    changed = sum(1 for r in results if r["status"] == "CHANGED")
    unchanged = sum(1 for r in results if r["status"] == "UNCHANGED")

    print(
        f"Results: ADDED={added}, DELETED={deleted}, CHANGED={changed}, UNCHANGED={unchanged}"
    )

    output_file = (
        args.output
        or f"data_diff_{table_name}_{args.source_env}_{args.target_env}.xlsx"
    )
    print(f"Generating Excel report: {output_file}")

    wb = excel_writer.create_workbook()
    excel_writer.add_data_diff_sheet(
        wb,
        "DataDiff",
        key_columns,
        compare_columns,
        args.source_env,
        args.target_env,
        results,
    )
    excel_writer.save_workbook(wb, output_file)

    print(f"Done. Report saved: {output_file}")


if __name__ == "__main__":
    main()
