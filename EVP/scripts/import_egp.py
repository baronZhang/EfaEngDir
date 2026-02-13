import openpyxl
import psycopg2
from psycopg2.extras import execute_values
import sys

# Configuration
DB_CONFIG = {
    "host": "111.229.142.51",
    "port": "5432",
    "database": "efa_dev_db",
    "user": "myuser",
    "password": "12345678zWD..",
}

EXCEL_FILE = "data/egpo.xlsx"
TABLE_NAME = "egp_grammar_items"

# Column Mapping: Excel Header -> DB Column
COLUMN_MAPPING = {
    "#": "item_number",
    "SuperCategory": "super_category",
    "SubCategory": "sub_category",
    "Level": "cefr_level",
    "Lexical Range": "lexical_range",
    "guideword": "guideword",
    "Can-do statement": "can_do_statement",
    "Example": "example",
}


def normalize_header(header):
    if header is None:
        return ""
    return str(header).strip().lower()


def main():
    print(f"Opening workbook: {EXCEL_FILE}")
    try:
        wb = openpyxl.load_workbook(EXCEL_FILE, read_only=True, data_only=True)
        sheet = wb.active
    except Exception as e:
        print(f"Error opening Excel file: {e}")
        sys.exit(1)

    # Read headers
    rows = sheet.iter_rows(values_only=True)
    try:
        header_row = next(rows)
    except StopIteration:
        print("Excel file is empty")
        sys.exit(1)

    # Create normalized mapping for robust matching
    normalized_mapping = {normalize_header(k): v for k, v in COLUMN_MAPPING.items()}

    # Map headers to indices
    header_map = {}
    for idx, header in enumerate(header_row):
        norm_h = normalize_header(header)
        if norm_h in normalized_mapping:
            header_map[normalized_mapping[norm_h]] = idx

    print(f"Mapped columns: {list(header_map.keys())}")

    # Verify all required columns are found
    missing_cols = set(COLUMN_MAPPING.values()) - set(header_map.keys())
    if missing_cols:
        print(f"WARNING: Missing columns in Excel: {missing_cols}")
        # Decide if critical. For now, we proceed but those will be NULL

    data_rows = []

    print("Reading rows...")
    for row_idx, row in enumerate(rows, start=2):
        row_data = {}
        has_data = False

        for db_col, col_idx in header_map.items():
            if col_idx < len(row):
                val = row[col_idx]
                if val is not None and str(val).strip() != "":
                    row_data[db_col] = val
                    has_data = True
                else:
                    row_data[db_col] = None
            else:
                row_data[db_col] = None

        if has_data:
            # Prepare tuple for insertion in fixed order
            # We need a consistent order for execute_values
            data_rows.append(row_data)

    print(f"Found {len(data_rows)} rows to insert.")

    if not data_rows:
        print("No data to insert.")
        return

    # Prepare SQL
    columns = list(COLUMN_MAPPING.values())
    query = f"INSERT INTO {TABLE_NAME} ({', '.join(columns)}) VALUES %s"

    # Convert dicts to list of tuples in correct order
    values = []
    for r in data_rows:
        values.append(tuple(r.get(col) for col in columns))

    print("Connecting to database...")
    conn = None
    try:
        conn = psycopg2.connect(**DB_CONFIG)
        cur = conn.cursor()

        print("Executing batch insert...")
        execute_values(cur, query, values)

        conn.commit()
        print("Transaction committed.")

        # Verify count
        cur.execute(f"SELECT count(*) FROM {TABLE_NAME}")
        count = cur.fetchone()[0]
        print(f"Total rows in table: {count}")

        cur.close()
    except Exception as e:
        print(f"Database error: {e}")
        if conn:
            conn.rollback()
            print("Transaction rolled back.")
        sys.exit(1)
    finally:
        if conn:
            conn.close()


if __name__ == "__main__":
    main()
