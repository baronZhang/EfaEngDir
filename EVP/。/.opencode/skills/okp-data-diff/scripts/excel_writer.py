import openpyxl
from openpyxl.styles import PatternFill, Font

FILL_ADDED = PatternFill(start_color="C6EFCE", end_color="C6EFCE", fill_type="solid")
FILL_DELETED = PatternFill(start_color="FFC7CE", end_color="FFC7CE", fill_type="solid")
FILL_CHANGED = PatternFill(start_color="FFEB9C", end_color="FFEB9C", fill_type="solid")
FILL_CHANGED_SOURCE = PatternFill(
    start_color="FFEB9C", end_color="FFEB9C", fill_type="solid"
)  # Source: Yellow
FILL_CHANGED_TARGET = PatternFill(
    start_color="9BC2E6", end_color="9BC2E6", fill_type="solid"
)  # Target: Light Blue
FILL_UNCHANGED = PatternFill(
    start_color="F2F2F2", end_color="F2F2F2", fill_type="solid"
)


def create_workbook():
    wb = openpyxl.Workbook()
    if "Sheet" in wb.sheetnames:
        wb.remove(wb["Sheet"])
    return wb


def add_diff_sheet(wb, sheet_name, headers, data, diff_type_col_index):
    ws = wb.create_sheet(title=sheet_name)

    ws.append(headers)
    for cell in ws[1]:
        cell.font = Font(bold=True)

    for row_data in data:
        ws.append(row_data)
        row_idx = ws.max_row
        diff_type = (
            str(row_data[diff_type_col_index]).upper()
            if row_data[diff_type_col_index]
            else ""
        )

        fill = None
        if "ADDED" in diff_type:
            fill = FILL_ADDED
        elif "DELETED" in diff_type:
            fill = FILL_DELETED
        elif "CHANGED" in diff_type:
            fill = FILL_CHANGED

        if fill:
            for cell in ws[row_idx]:
                cell.fill = fill

    auto_adjust_columns(ws)
    return ws


def add_tables_sheet(wb, source_env, target_env, source_tables, target_tables):
    """
    Table-level comparison sheet.
    Returns: set of common tables (tables existing in both environments)
    """
    ws = wb.create_sheet(title="Tables")

    headers = ["TableName", "Status", f"In_{source_env}", f"In_{target_env}"]
    ws.append(headers)
    for cell in ws[1]:
        cell.font = Font(bold=True)

    source_set = set(source_tables)
    target_set = set(target_tables)

    common_tables = source_set & target_set
    added_tables = source_set - target_set  # Only in source
    deleted_tables = target_set - source_set  # Only in target

    all_tables = sorted(source_set | target_set)

    for table in all_tables:
        if table in added_tables:
            status = "ADDED"
            in_source, in_target = "Yes", "No"
        elif table in deleted_tables:
            status = "DELETED"
            in_source, in_target = "No", "Yes"
        else:
            status = "MATCH"
            in_source, in_target = "Yes", "Yes"

        ws.append([table, status, in_source, in_target])
        row_idx = ws.max_row

        # Only color ADDED/DELETED rows, NOT MATCH
        if status == "ADDED":
            for cell in ws[row_idx]:
                cell.fill = FILL_ADDED
        elif status == "DELETED":
            for cell in ws[row_idx]:
                cell.fill = FILL_DELETED
        # MATCH: no fill applied

    auto_adjust_columns(ws)
    return common_tables


def add_columns_sheet(
    wb, source_env, target_env, source_data, target_data, common_tables
):
    ws = wb.create_sheet(title="Columns")

    headers = [
        "TableName",
        "ColumnName",
        "Status",
        f"{source_env}_DataType",
        f"{source_env}_MaxLen",
        f"{source_env}_Nullable",
        f"{source_env}_Default",
        f"{target_env}_DataType",
        f"{target_env}_MaxLen",
        f"{target_env}_Nullable",
        f"{target_env}_Default",
    ]
    ws.append(headers)
    for cell in ws[1]:
        cell.font = Font(bold=True)

    source_map = {}
    for row in source_data:
        table = row.get("TableName", "")
        if table in common_tables:
            key = (table, row.get("ColumnName", ""))
            source_map[key] = row

    target_map = {}
    for row in target_data:
        table = row.get("TableName", "")
        if table in common_tables:
            key = (table, row.get("ColumnName", ""))
            target_map[key] = row

    all_keys = sorted(set(source_map.keys()) | set(target_map.keys()))

    comparison_pairs = [(4, 8), (5, 9), (6, 10), (7, 11)]

    for key in all_keys:
        table_name, col_name = key
        s = source_map.get(key)
        t = target_map.get(key)

        if s and not t:
            row_data = [
                table_name,
                col_name,
                "ADDED",
                s.get("DataType", ""),
                s.get("max_length", ""),
                s.get("is_nullable", ""),
                s.get("DefaultValue", ""),
                "",
                "",
                "",
                "",
            ]
            ws.append(row_data)
            row_idx = ws.max_row
            for cell in ws[row_idx]:
                cell.fill = FILL_ADDED

        elif t and not s:
            row_data = [
                table_name,
                col_name,
                "DELETED",
                "",
                "",
                "",
                "",
                t.get("DataType", ""),
                t.get("max_length", ""),
                t.get("is_nullable", ""),
                t.get("DefaultValue", ""),
            ]
            ws.append(row_data)
            row_idx = ws.max_row
            for cell in ws[row_idx]:
                cell.fill = FILL_DELETED

        else:
            s_vals = [
                s.get("DataType", ""),
                s.get("max_length", ""),
                s.get("is_nullable", ""),
                s.get("DefaultValue", ""),
            ]
            t_vals = [
                t.get("DataType", ""),
                t.get("max_length", ""),
                t.get("is_nullable", ""),
                t.get("DefaultValue", ""),
            ]

            status = "MATCH" if s_vals == t_vals else "CHANGED"

            row_data = [
                table_name,
                col_name,
                status,
                s_vals[0],
                s_vals[1],
                s_vals[2],
                s_vals[3],
                t_vals[0],
                t_vals[1],
                t_vals[2],
                t_vals[3],
            ]
            ws.append(row_data)
            row_idx = ws.max_row

            if status == "CHANGED":
                for i, (src_col, tgt_col) in enumerate(comparison_pairs):
                    if s_vals[i] != t_vals[i]:
                        ws.cell(row=row_idx, column=src_col).fill = FILL_CHANGED
                        ws.cell(row=row_idx, column=tgt_col).fill = FILL_CHANGED

    auto_adjust_columns(ws)
    return ws


def auto_adjust_columns(ws):
    for col in ws.columns:
        max_length = 0
        column = col[0].column_letter
        for cell in col:
            try:
                if len(str(cell.value)) > max_length:
                    max_length = len(str(cell.value))
            except:
                pass
        adjusted_width = max_length + 2
        ws.column_dimensions[column].width = adjusted_width


ILLEGAL_CHARS_RE = None


def _sanitize_value(val):
    """Remove illegal characters for Excel cells."""
    global ILLEGAL_CHARS_RE
    if ILLEGAL_CHARS_RE is None:
        import re

        ILLEGAL_CHARS_RE = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f]")
    if isinstance(val, str):
        return ILLEGAL_CHARS_RE.sub("", val)
    return val


def add_data_diff_sheet(
    wb, sheet_name, key_columns, compare_columns, source_env, target_env, results
):
    """
    Side-by-side data diff with cell-level coloring for CHANGED rows.

    Args:
        key_columns: list of key column names
        compare_columns: list of columns to compare (excluding keys)
        source_env: source environment name
        target_env: target environment name
        results: list of dicts with keys: keys, source, target, status
    """
    ws = wb.create_sheet(title=sheet_name)

    # Headers: keys + interleaved [Source_col, Target_col] + Status
    headers = list(key_columns)
    for col in compare_columns:
        headers.append(f"{source_env}_{col}")
        headers.append(f"{target_env}_{col}")
    headers.append("Status")

    ws.append(headers)
    for cell in ws[1]:
        cell.font = Font(bold=True)

    for result in results:
        source = result["source"]
        target = result["target"]
        status = result["status"]

        row_data = [_sanitize_value(v) for v in result["keys"]]
        for col in compare_columns:
            row_data.append(_sanitize_value(source.get(col, "") if source else ""))
            row_data.append(_sanitize_value(target.get(col, "") if target else ""))
        row_data.append(status)

        ws.append(row_data)
        row_idx = ws.max_row

        if status == "ADDED":
            for cell in ws[row_idx]:
                cell.fill = FILL_ADDED
        elif status == "DELETED":
            for cell in ws[row_idx]:
                cell.fill = FILL_DELETED
        elif status == "CHANGED":
            # Cell-level: only differing pairs get distinct colors
            for i, col in enumerate(compare_columns):
                src_val = source.get(col, "") if source else ""
                tgt_val = target.get(col, "") if target else ""
                if src_val != tgt_val:
                    src_col_idx = len(key_columns) + (i * 2) + 1
                    tgt_col_idx = len(key_columns) + (i * 2) + 2
                    ws.cell(row=row_idx, column=src_col_idx).fill = FILL_CHANGED_SOURCE
                    ws.cell(row=row_idx, column=tgt_col_idx).fill = FILL_CHANGED_TARGET
        # UNCHANGED: no fill applied

    auto_adjust_columns(ws)
    return ws


def save_workbook(wb, filename):
    wb.save(filename)
