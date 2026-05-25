import argparse
from pathlib import Path
from shutil import copyfile
import pandas as pd
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.utils import get_column_letter
from openpyxl import load_workbook
from datetime import datetime



BASE_DIR = Path(__file__).resolve().parent
OUTPUT_PATH = BASE_DIR / "audit_output.xlsx"
REPORTS_DIR_NAME = "reports"  
TEMPLATE_CANDIDATES = {
    "weekly": [
        BASE_DIR / "template_weekly.xlsm",
        BASE_DIR / "template_weekly.xlsx",
        BASE_DIR.parent / "template_weekly.xlsm",
        BASE_DIR.parent / "template_weekly.xlsx",
    ],
    "cumulative": [
        BASE_DIR / "template_cumulative.xlsm",
        BASE_DIR / "template_cumulative.xlsx",
        BASE_DIR.parent / "template_cumulative.xlsm",
        BASE_DIR.parent / "template_cumulative.xlsx",
    ],
}

REPORT_TYPE_TO_CSV_MAP = {
    "cumulative": {
        "useraudit_raw_dump": "cumulative_user_audit.csv",
        "chklist_raw_dump": "cumulative_user_checklist_audit.csv",
        "chklst_raw_dump": "cumulative_user_checklist_audit.csv",
        "rcm_raw_dump": "cumulative_user_rcm_generation.csv",
        "usr_raw_dump": "cumulative_user_invitation_audit.csv",
        "document_upload_audit": "cumulative_upload_audit.csv",
    },
    "weekly": {
        "useraudit_raw_dump": "weekly_user_audit.csv",
        "chklist_raw_dump": "weekly_user_checklist_audit.csv",
        "chklst_raw_dump": "weekly_user_checklist_audit.csv",
        "rcm_raw_dump": "weekly_user_rcm_generation.csv",
        "usr_raw_dump": "weekly_user_invitation_audit.csv",
        "document_upload_audit": "weekly_upload_audit.csv",
    },
}


def load_sheet(file_path, report_type, primary_name, *fallback_names):
    if file_path.is_dir():
        csv_map = REPORT_TYPE_TO_CSV_MAP[report_type]
        for name in (primary_name, *fallback_names):
            if name in csv_map:
                csv_file = file_path / csv_map[name]
                if csv_file.exists():
                    df = pd.read_csv(csv_file)
                    df.columns = [col.strip() for col in df.columns]
                    df = df.rename(columns={
                        "lob": "LoB",
                        "LOB": "LoB",
                        "LoB": "LoB",
                    })

                    # strip spaces (very important)
                    for col in df.columns:
                        if df[col].dtype == "object":
                            df[col] = df[col].astype(str).str.strip()

                    return df

        raise FileNotFoundError(
            f"No CSV found for '{primary_name}' in {file_path}"
        )

    else:
        # Excel logic unchanged (reference code)
        workbook = pd.ExcelFile(file_path)
        available_sheets = set(workbook.sheet_names)

        for sheet_name in (primary_name, *fallback_names):
            if sheet_name in available_sheets:
                return pd.read_excel(workbook, sheet_name=sheet_name)

        raise ValueError(
            f"Worksheet '{primary_name}' not found. Available sheets: {sorted(available_sheets)}"
        )


def parse_args():
    parser = argparse.ArgumentParser(
        description="Generate audit summaries from a Complieaze usage workbook or reports directory."
    )
    parser.add_argument(
        "input_path",
        nargs="?",
        help="Optional path to the input Excel workbook or reports directory.",
    )
    parser.add_argument(
        "-o",
        "--output",
        help="Optional path for the generated output workbook.",
    )
    parser.add_argument(
        "--type",
        choices=["weekly", "cumulative"],
        help="Prefer a weekly or cumulative workbook when auto-detecting the input file.",
    )
    parser.add_argument(
        "--template",
        help="Optional path to the reference/template workbook with pivot tables.",
    )
    return parser.parse_args()


def detect_input_path(base_dir, report_type=None):
    # Priority 1: Look for a standard reports directory.
    reports_dir = base_dir / REPORTS_DIR_NAME
    if reports_dir.is_dir():
        detect_type = report_type or "cumulative"
        if (reports_dir / REPORT_TYPE_TO_CSV_MAP[detect_type]["useraudit_raw_dump"]).exists():
            return reports_dir

    if report_type == "weekly":
        patterns = [
            "Complieaze - Weekly Usage Stats *.xlsx",
            "Complieaze_weekly_usage.xlsx",
        ]
    elif report_type == "cumulative":
        patterns = [
            "Complieaze -Cumulative Usage Stats as on *.xlsx",
        ]
    else:
        patterns = [
            "Complieaze - Weekly Usage Stats *.xlsx",
            "Complieaze -Cumulative Usage Stats as on *.xlsx",
            "Complieaze_weekly_usage.xlsx",
        ]

    matches = []
    for pattern in patterns:
        matches.extend(base_dir.glob(pattern))

    unique_matches = sorted({path.resolve() for path in matches}, key=lambda path: path.stat().st_mtime, reverse=True)
    if not unique_matches:
        raise FileNotFoundError(
            f"No matching Complieaze workbook or '{REPORTS_DIR_NAME}' directory found in the current folder."
        )

    return unique_matches[0]


# def default_output_path(input_path, report_type):
#     base_name = input_path.stem if input_path.is_file() else input_path.name
#     return BASE_DIR / f"{base_name}_{report_type}_output.xlsx"

def default_output_path(input_path, report_type):
    today = datetime.now().strftime("%d-%b-%y")  # Example: 08-Apr-26

    if report_type == "weekly":
        filename = f"Complieaze - Weekly Usage Stats as on {today}.xlsx"
    else:
        filename = f"Complieaze - Cumulative Usage Stats as on {today}.xlsx"

    out_dir = BASE_DIR / "Summary-Reports"
    out_dir.mkdir(parents=True, exist_ok=True)
    return out_dir / filename


def resolve_paths():
    args = parse_args()
    report_type = args.type or "cumulative"
    input_path = (
        Path(args.input_path).expanduser().resolve()
        if args.input_path
        else detect_input_path(BASE_DIR, report_type=report_type)
    )
    output_path = (
        Path(args.output).expanduser().resolve()
        if args.output
        else default_output_path(input_path, report_type)
    )
    template_path = (
        Path(args.template).expanduser().resolve()
        if args.template
        else detect_template_path(report_type)
    )
    return input_path, output_path, template_path, report_type


def detect_template_path(report_type):
    for candidate in TEMPLATE_CANDIDATES[report_type]:
        if candidate.exists():
            return candidate.resolve()

    raise FileNotFoundError(
        f"Could not find a template for report type '{report_type}'. "
        f"Expected one of: {[str(p.name) for p in TEMPLATE_CANDIDATES[report_type]]}. "
        "Place it in the project folder or pass it explicitly with --template."
    )


def load_optional_sheet(file_path, report_type, primary_name, *fallback_names):
    try:
        return load_sheet(file_path, report_type, primary_name, *fallback_names)
    except (ValueError, FileNotFoundError):
        return None


def require_columns(df, sheet_name, required_columns):
    missing_columns = [column for column in required_columns if column not in df.columns]
    if missing_columns:
        raise ValueError(
            f"Sheet '{sheet_name}' is missing required columns: {missing_columns}. "
            f"Found columns: {list(df.columns)}"
        )

def normalize_username_key(series):
    return series.astype(str).str.strip().str.lower()


def build_user_reference(usr_df):
    ref = usr_df.rename(columns={"user_name": "display_username"}).copy()
    ref["username_key"] = normalize_username_key(ref["display_username"])
    return ref[["username_key", "display_username", "LoB"]].drop_duplicates("username_key")


# def enrich_user_sheet(df, user_reference, username_col="username"):
#     enriched_df = df.copy()

#     # Clean username (VERY IMPORTANT to avoid mismatch)
#     enriched_df[username_col] = enriched_df[username_col].astype(str).str.strip()

#     # Create join key
#     enriched_df["username_key"] = normalize_username_key(enriched_df[username_col])

#     # Ensure user_reference is clean and UNIQUE (prevents duplication)
#     user_reference_clean = user_reference.copy()
#     user_reference_clean["display_username"] = (
#         user_reference_clean["display_username"].astype(str).str.strip()
#     )
#     user_reference_clean = user_reference_clean.drop_duplicates("username_key")

#     # Safe merge (no duplication now)
#     enriched_df = enriched_df.merge(
#         user_reference_clean,
#         on="username_key",
#         how="left",
#         suffixes=("", "_from_usr"),
#     )

#     # Fill missing values
#     enriched_df["display_username"] = enriched_df["display_username"].fillna(
#         enriched_df[username_col]
#     )

#     enriched_df["LoB"] = enriched_df["LoB"].fillna(
#         enriched_df["LoB_from_usr"]
#     )

#     return enriched_df.drop(columns=["LoB_from_usr"], errors="ignore")

def normalize_lob_column(df):
    if "LoB" in df.columns:
        normalized_df = df.copy()
    elif "lob" in df.columns:
        normalized_df = df.rename(columns={"lob": "LoB"})
    else:
        normalized_df = df.copy()

    if "LoB" in normalized_df.columns:
        normalized_df["LoB"] = normalized_df["LoB"].replace(["nan", "NaN", "None"], pd.NA)
        normalized_df["LoB"] = normalized_df["LoB"].fillna("")

    return normalized_df


def enrich_user_sheet(df, user_reference, username_col="username"):
    enriched_df = normalize_lob_column(df)
    enriched_df = enriched_df.copy()
    enriched_df["username_key"] = normalize_username_key(enriched_df[username_col])
    enriched_df = enriched_df.merge(
        user_reference,
        on="username_key",
        how="left",
        suffixes=("", "_from_usr"),
    )
    enriched_df["display_username"] = enriched_df["display_username"].fillna(
        enriched_df[username_col]
    )
    enriched_df["LoB"] = enriched_df["LoB"].fillna(enriched_df["LoB_from_usr"])
    return enriched_df.drop(columns=["LoB_from_usr"], errors="ignore")


def count_command_total(df, command_name):
    return int(df.loc[df["command"] == command_name, "count"].sum())


def extract_document_upload_total(doc_upload_sheet):
    if doc_upload_sheet is None:
        return None

    counts = pd.to_numeric(doc_upload_sheet.iloc[:, -1], errors="coerce").dropna()
    if counts.empty:
        return None

    return int(counts.sum())


def clear_sheet_values(worksheet, start_row=1, start_col=1):
    for row in worksheet.iter_rows(
        min_row=start_row,
        max_row=worksheet.max_row,
        min_col=start_col,
        max_col=worksheet.max_column,
    ):
        for cell in row:
            cell.value = None


def write_dataframe_to_sheet(
    worksheet,
    df,
    start_row=1,
    start_col=1,
    include_header=True,
    make_header_bold=True,
):
    header_fill = PatternFill(start_color="1F4E78", end_color="1F4E78", fill_type="solid")
    header_font = Font(name="Segoe UI", bold=True, size=11, color="FFFFFF")
    data_font = Font(name="Segoe UI", size=11, color="333333")
    alt_row_fill = PatternFill(start_color="F2F2F2", end_color="F2F2F2", fill_type="solid")
    white_fill = PatternFill(start_color="FFFFFF", end_color="FFFFFF", fill_type="solid")

    thin_border = Border(
        left=Side(style="thin", color="BFBFBF"),
        right=Side(style="thin", color="BFBFBF"),
        top=Side(style="thin", color="BFBFBF"),
        bottom=Side(style="thin", color="BFBFBF")
    )
    center_alignment = Alignment(horizontal="center", vertical="center")
    
    col_widths = {}
    row_cursor = start_row
    
    worksheet.sheet_view.showGridLines = False

    if include_header:
        worksheet.row_dimensions[row_cursor].height = 20
        for col_offset, column_name in enumerate(df.columns):
            col_letter = get_column_letter(start_col + col_offset)
            cell = worksheet.cell(row=row_cursor, column=start_col + col_offset, value=column_name)
            
            cell.fill = header_fill
            cell.border = thin_border
            cell.alignment = center_alignment
            if make_header_bold:
                cell.font = header_font
                
            col_widths[col_letter] = len(str(column_name)) + 4
        row_cursor += 1
        worksheet.freeze_panes = worksheet["A2"]

    for row_idx, row_values in enumerate(df.itertuples(index=False, name=None)):
        fill = alt_row_fill if row_idx % 2 == 0 else white_fill
        worksheet.row_dimensions[row_cursor].height = 18
        for col_offset, value in enumerate(row_values):
            col_letter = get_column_letter(start_col + col_offset)
            cell = worksheet.cell(row=row_cursor, column=start_col + col_offset, value=value)
            cell.border = thin_border
            cell.fill = fill
            cell.font = data_font
            
            # Optionally format dates or numbers if needed, but text is fine.
            val_len = len(str(value))
            if val_len > col_widths.get(col_letter, 0):
                col_widths[col_letter] = val_len
        row_cursor += 1

    # Apply auto widths
    for col_letter, width in col_widths.items():
        worksheet.column_dimensions[col_letter].width = min(width + 4, 50)


def write_static_pivot_to_sheet(
    worksheet,
    df,
    index_cols,
    value_col,
    sheet_title=None,
    start_row=1,
    start_col=1,
):
    df = df.copy()
    for col in index_cols:
        df[col] = df[col].apply(lambda x: "(blank)" if pd.isna(x) or str(x).strip() == "" else x)

    grouped = df.groupby(index_cols, as_index=False, dropna=False)[value_col].sum()
    grouped = grouped.sort_values(index_cols, na_position="last")
    
    output_rows = []
    
    if len(index_cols) >= 1:
        primary_col = index_cols[0]
        current_primary = None
        primary_sum = 0
        last_indices = {col: None for col in index_cols}
        
        for _, row in grouped.iterrows():
            primary_val = row[primary_col]
            
            if current_primary is not None and primary_val != current_primary:
                sub_row = {col: "" for col in index_cols}
                sub_row[primary_col] = f"{current_primary} Total"
                sub_row[value_col] = primary_sum
                sub_row["_is_subtotal"] = True
                output_rows.append(sub_row)
                
                primary_sum = 0
                last_indices = {col: None for col in index_cols}
            
            current_primary = primary_val
            primary_sum += row[value_col]
            
            new_row = {"_is_subtotal": False, value_col: row[value_col]}
            
            parent_changed = False
            for col in index_cols:
                val = row[col]
                if val != last_indices[col] or parent_changed:
                    new_row[col] = val
                    last_indices[col] = val
                    parent_changed = True
                else:
                    new_row[col] = "" 
                    
            output_rows.append(new_row)
            
        if current_primary is not None:
             sub_row = {col: "" for col in index_cols}
             sub_row[primary_col] = f"{current_primary} Total"
             sub_row[value_col] = primary_sum
             sub_row["_is_subtotal"] = True
             output_rows.append(sub_row)
             
        # Grand Total
        grand_total_row = {col: "" for col in index_cols}
        grand_total_row[primary_col] = "Grand Total"
        grand_total_row[value_col] = df[value_col].sum()
        grand_total_row["_is_subtotal"] = True
        output_rows.append(grand_total_row)

    pivot_df = pd.DataFrame(output_rows)
    
    thin_border = Border(
        left=Side(style="thin", color="BFBFBF"),
        right=Side(style="thin", color="BFBFBF"),
        top=Side(style="thin", color="BFBFBF"),
        bottom=Side(style="thin", color="BFBFBF")
    )
    
    header_fill = PatternFill(start_color="1F4E78", end_color="1F4E78", fill_type="solid")
    header_font = Font(name="Segoe UI", bold=True, size=11, color="FFFFFF")
    subtotal_font = Font(name="Segoe UI", bold=True, size=11, color="333333")
    data_font = Font(name="Segoe UI", size=11, color="333333")
    alt_row_fill = PatternFill(start_color="F2F2F2", end_color="F2F2F2", fill_type="solid")
    white_fill = PatternFill(start_color="FFFFFF", end_color="FFFFFF", fill_type="solid")
    
    row_cursor = start_row
    worksheet.sheet_view.showGridLines = False
    
    if sheet_title:
        cell = worksheet.cell(row=row_cursor, column=start_col, value=sheet_title)
        cell.font = Font(name="Segoe UI", bold=True, size=14, color="1F4E78")
        worksheet.row_dimensions[row_cursor].height = 25
        row_cursor += 1

    headers = index_cols + [f"SUM of {value_col}"]
    worksheet.row_dimensions[row_cursor].height = 20
    for col_idx, col_name in enumerate(headers, start=start_col):
        cell = worksheet.cell(row=row_cursor, column=col_idx, value=col_name)
        cell.font = header_font
        cell.fill = header_fill
        cell.border = thin_border
    
    worksheet.freeze_panes = worksheet.cell(row=row_cursor + 1, column=start_col)
    row_cursor += 1
    
    col_widths = {get_column_letter(start_col + i): len(col_name) + 4 for i, col_name in enumerate(headers)}

    for row_idx, (_, row) in enumerate(pivot_df.iterrows()):
        is_sub = row["_is_subtotal"]
        fill = alt_row_fill if row_idx % 2 == 0 else white_fill
        font = subtotal_font if is_sub else data_font
        worksheet.row_dimensions[row_cursor].height = 18
        
        for i, col_name in enumerate(index_cols):
            val = row[col_name]
            col_letter = get_column_letter(start_col + i)
            cell = worksheet.cell(row=row_cursor, column=start_col + i, value=val)
            cell.border = thin_border
            cell.fill = fill
            cell.font = font
                
            val_len = len(str(val))
            if val_len > col_widths.get(col_letter, 0):
                col_widths[col_letter] = val_len

        val_cell = worksheet.cell(row=row_cursor, column=start_col + len(index_cols), value=row[value_col])
        val_cell.border = thin_border
        val_cell.fill = fill
        val_cell.font = font
            
        row_cursor += 1

    for col_letter, width in col_widths.items():
        worksheet.column_dimensions[col_letter].width = min(width + 4, 50)


def populate_summary_sheet(worksheet, summary_rows, report_type):
    # Hide grid lines for a cleaner look
    worksheet.sheet_view.showGridLines = False

    # Define color palette
    brand_primary = "1F4E78"  # Professional Navy Blue
    header_bg = "1F4E78"      # Professional Navy Blue
    alt_row_bg = "F2F2F2"     # Soft Gray
    border_color = "BFBFBF"   # Defined Gray Border
    text_color = "333333"     # Dark Gray for text

    # Styles
    title_font = Font(name="Segoe UI", bold=True, size=22, color=brand_primary)
    subtitle_font = Font(name="Segoe UI", italic=True, size=11, color="7F7F7F")
    header_font = Font(name="Segoe UI", bold=True, size=13, color="FFFFFF")
    metric_font = Font(name="Segoe UI", size=12, color=text_color)
    value_font = Font(name="Segoe UI", bold=True, size=12, color=text_color)

    header_fill = PatternFill(start_color=header_bg, end_color=header_bg, fill_type="solid")
    alt_row_fill = PatternFill(start_color=alt_row_bg, end_color=alt_row_bg, fill_type="solid")
    white_fill = PatternFill(start_color="FFFFFF", end_color="FFFFFF", fill_type="solid")

    thin_border = Border(
        left=Side(style="thin", color=border_color),
        right=Side(style="thin", color=border_color),
        top=Side(style="thin", color=border_color),
        bottom=Side(style="thin", color=border_color)
    )

    left_align = Alignment(horizontal="left", vertical="center", wrap_text=True)
    center_align = Alignment(horizontal="center", vertical="center")

    title_text = (
        "Weekly Usage Stats Summary"
        if report_type == "weekly"
        else "Cumulative Usage Stats Summary"
    )

    # 1. Title
    title_cell = worksheet["B2"]
    title_cell.value = title_text
    title_cell.font = title_font
    worksheet.merge_cells("B2:D2")
    worksheet.row_dimensions[2].height = 30

    # 2. Subtitle / timestamp
    from datetime import datetime
    subtitle_cell = worksheet["B3"]
    subtitle_cell.value = f"Generated on {datetime.now().strftime('%Y-%m-%d %H:%M')}"
    subtitle_cell.font = subtitle_font
    worksheet.merge_cells("B3:D3")
    worksheet.row_dimensions[3].height = 20

    # 3. Table Headers
    header_metric = worksheet["B5"]
    header_value = worksheet["C5"]

    header_metric.value = "Metric"
    header_metric.font = header_font
    header_metric.fill = header_fill
    header_metric.alignment = center_align
    header_metric.border = thin_border

    header_value.value = "Count"
    header_value.font = header_font
    header_value.fill = header_fill
    header_value.alignment = center_align
    header_value.border = thin_border

    worksheet.row_dimensions[5].height = 25

    # 4. Populate rows
    max_metric_len = 15
    max_value_len = 10

    for idx, (metric, value) in enumerate(summary_rows):
        row_index = idx + 6
        metric_cell = worksheet.cell(row=row_index, column=2, value=metric)
        value_cell = worksheet.cell(row=row_index, column=3, value=value)

        # Alternating background
        fill = alt_row_fill if idx % 2 == 0 else white_fill

        metric_cell.border = thin_border
        metric_cell.font = metric_font
        metric_cell.fill = fill
        metric_cell.alignment = left_align

        value_cell.border = thin_border
        value_cell.font = value_font
        value_cell.fill = fill
        value_cell.alignment = center_align

        worksheet.row_dimensions[row_index].height = 22

        max_metric_len = max(max_metric_len, len(str(metric)))
        max_value_len = max(max_value_len, len(str(value)))

    # Adjust Column Widths
    worksheet.column_dimensions["A"].width = 4   # Left margin
    worksheet.column_dimensions["B"].width = max_metric_len + 8
    worksheet.column_dimensions["C"].width = max_value_len + 12


def write_dataframe_values(worksheet, df, start_row=1, start_col=1, include_header=True):
    header_fill = PatternFill(start_color="1F4E78", end_color="1F4E78", fill_type="solid")
    header_font = Font(name="Segoe UI", bold=True, size=11, color="FFFFFF")
    data_font = Font(name="Segoe UI", size=11, color="333333")
    alt_row_fill = PatternFill(start_color="F2F2F2", end_color="F2F2F2", fill_type="solid")
    white_fill = PatternFill(start_color="FFFFFF", end_color="FFFFFF", fill_type="solid")
    thin_border = Border(
        left=Side(style="thin", color="BFBFBF"),
        right=Side(style="thin", color="BFBFBF"),
        top=Side(style="thin", color="BFBFBF"),
        bottom=Side(style="thin", color="BFBFBF")
    )
    
    row_cursor = start_row
    col_widths = {}
    
    worksheet.sheet_view.showGridLines = False

    if include_header:
        worksheet.row_dimensions[row_cursor].height = 20
        for col_offset, column_name in enumerate(df.columns):
            cell = worksheet.cell(
                row=row_cursor,
                column=start_col + col_offset,
                value=column_name,
            )
            cell.fill = header_fill
            cell.font = header_font
            cell.border = thin_border
            col_widths[start_col + col_offset] = len(str(column_name)) + 2
        
        # Freeze panes
        worksheet.freeze_panes = worksheet.cell(row=row_cursor + 1, column=start_col)
        row_cursor += 1

    for row_idx, row_values in enumerate(df.itertuples(index=False, name=None)):
        fill = alt_row_fill if row_idx % 2 == 0 else white_fill
        worksheet.row_dimensions[row_cursor].height = 18
        for col_offset, value in enumerate(row_values):
            if pd.isna(value):
                value = None
            cell = worksheet.cell(
                row=row_cursor,
                column=start_col + col_offset,
                value=value,
            )
            cell.border = thin_border
            cell.fill = fill
            cell.font = data_font
            val_len = len(str(value))
            if val_len > col_widths.get(start_col + col_offset, 0):
                col_widths[start_col + col_offset] = val_len
        row_cursor += 1

    for col_idx, width in col_widths.items():
        col_letter = get_column_letter(col_idx)
        worksheet.column_dimensions[col_letter].width = min(width + 4, 50)


def update_pivot_cache_sources(workbook, source_ranges):
    for worksheet in workbook.worksheets:
        for pivot in getattr(worksheet, "_pivots", []):
            cache = getattr(pivot, "cache", None)
            if cache is None or cache.cacheSource is None:
                continue

            worksheet_source = cache.cacheSource.worksheetSource
            if worksheet_source is None:
                continue

            source_sheet = worksheet_source.sheet
            if source_sheet in source_ranges:
                worksheet_source.ref = source_ranges[source_sheet]
                cache.refreshOnLoad = True
                cache.invalid = True



def rename_columns_for_reference_sheet(df, sheet_name):
    output_df = df.copy()
    if sheet_name in {"useraudit_raw_dump", "rcm_raw_dump"}:
        output_df = output_df.rename(columns={"LoB": "lob"})
    elif sheet_name == "document_upload_audit":
        output_df = output_df.rename(
            columns={
                "regulator": "Regulator",
                "document_uploader": "Document_uploader",
                "count": "Count",
            }
        )
    return output_df



def main():
    input_path, output_path, template_path, report_type = resolve_paths()

    # -------- LOAD DATA (ONLY via load_sheet) --------
    useraudit_raw = normalize_lob_column(load_sheet(input_path, report_type, "useraudit_raw_dump"))
    checklist_raw = normalize_lob_column(load_sheet(input_path, report_type, "chklist_raw_dump", "chklst_raw_dump"))
    rcm_raw = normalize_lob_column(load_sheet(input_path, report_type, "rcm_raw_dump"))
    usr_raw = normalize_lob_column(load_sheet(input_path, report_type, "usr_raw_dump"))
    existing_doc_upload = load_optional_sheet(input_path, report_type, "document_upload_audit")

    # -------- FIX usr_raw COLUMN (CRITICAL) --------
    if "username" in usr_raw.columns and "user_name" not in usr_raw.columns:
        usr_raw.rename(columns={"username": "user_name"}, inplace=True)

    # -------- CLEAN COLUMN NAMES --------
    useraudit_raw.columns = useraudit_raw.columns.str.strip()
    checklist_raw.columns = checklist_raw.columns.str.strip()
    rcm_raw.columns = rcm_raw.columns.str.strip()
    usr_raw.columns = usr_raw.columns.str.strip()

    if existing_doc_upload is not None:
        existing_doc_upload.columns = existing_doc_upload.columns.str.strip()

    # -------- VALIDATE --------
    require_columns(useraudit_raw, "useraudit_raw_dump", ["username", "LoB", "command", "count"])
    require_columns(
        checklist_raw,
        "chklist_raw_dump",
        ["username", "LoB", "regulator_name", "count"],
    )
    require_columns(rcm_raw, "rcm_raw_dump", ["username", "LoB", "regulator_name", "count"])
    require_columns(usr_raw, "usr_raw_dump", ["user_name", "LoB", "invitation_status"])

    # -------- PROCESS --------
    user_reference = build_user_reference(usr_raw)
    useraudit = enrich_user_sheet(useraudit_raw, user_reference)
    checklist = enrich_user_sheet(checklist_raw, user_reference)

    useraudit_summary = (
        useraudit.groupby(
            ["display_username", "LoB", "command"],
            as_index=False,
            dropna=False,
        )["count"]
        .sum()
        .rename(columns={"display_username": "username"})
        .sort_values(["username", "LoB", "command"], na_position="last")
    )

    command_summary = (
        useraudit.groupby("command", as_index=False)["count"]
        .sum()
        .sort_values("command")
    )

    checklist_summary = (
        checklist.groupby(
            ["display_username", "LoB", "regulator_name"],
            as_index=False,
            dropna=False,
        )["count"]
        .sum()
        .rename(columns={"display_username": "username"})
        .sort_values(["username", "LoB", "regulator_name"], na_position="last")
    )

    # -------- DOCUMENT UPLOAD TOTAL (REFERENCE LOGIC) --------
    documents_uploaded_total = extract_document_upload_total(existing_doc_upload)
    if documents_uploaded_total is None:
        documents_uploaded_total = count_command_total(useraudit_raw, "upload_docs")

    # -------- SUMMARY --------
    summary_rows = [
        ("Total Users configured", int(usr_raw["user_name"].count())),
        ("Total Users accepted Invite", int((usr_raw["invitation_status"] == "Accepted").sum())),
        ("No. of users logged in", int(useraudit_raw["username"].nunique())),
        ("Total Checklist generated ", int(checklist_raw["count"].sum())),
        ("Total Document pairs Compared", count_command_total(useraudit_raw, "comparedoc")),
        ("Total Documents browsed ", count_command_total(useraudit_raw, "browse_document")),
        ("Total Circulars accessed for Q & A", count_command_total(useraudit_raw, "circular")),
        ("Total Changes in documentes referred to ", count_command_total(useraudit_raw, "changes")),
        ("Total References in documentes referred to ", count_command_total(useraudit_raw, "references")),
        ("Total documents uploaded ", documents_uploaded_total),
        ("Total RCM generated ", int(rcm_raw["count"].sum())),
    ]

    # -------- TEMPLATE APPROACH --------
    # The template contains the actual Excel pivot tables and formatting. We only
    # refresh the source data sheets and helper sheets, then let Excel refresh the
    # pivots from the updated raw dumps when the file is opened.
    copyfile(template_path, output_path)
    workbook = load_workbook(output_path)

    raw_sheet_frames = {
        "useraudit_raw_dump": rename_columns_for_reference_sheet(
            useraudit_raw, "useraudit_raw_dump"
        ),
        "chklist_raw_dump": checklist_raw,
        "rcm_raw_dump": rename_columns_for_reference_sheet(rcm_raw, "rcm_raw_dump"),
        "usr_raw_dump": usr_raw,
    }

    for sheet_name, df_raw in raw_sheet_frames.items():
        worksheet = workbook[sheet_name]
        clear_sheet_values(worksheet)
        write_dataframe_values(worksheet, df_raw)

    if existing_doc_upload is not None:
        worksheet = workbook["document_upload_audit"]
        clear_sheet_values(worksheet, start_row=3, start_col=1)
        write_dataframe_values(
            worksheet,
            rename_columns_for_reference_sheet(existing_doc_upload, "document_upload_audit"),
            start_row=3,
        )

    command_ws = workbook["useraudit_sum_up"]
    if not getattr(command_ws, "_pivots", []):
        clear_sheet_values(command_ws)
        write_dataframe_values(command_ws, command_summary)

    summary_ws = workbook["Summary"]
    clear_sheet_values(summary_ws)
    populate_summary_sheet(summary_ws, summary_rows, report_type)

    update_pivot_cache_sources(
        workbook,
        {
            "useraudit_raw_dump": f"A1:D{len(useraudit_raw) + 1}",
            "chklist_raw_dump": f"A1:E{len(checklist_raw) + 1}",
        },
    )

    workbook.save(output_path)

    print(f"Input source: {input_path}")
    print(f"Report type: {report_type}")
    print(f"Template workbook: {template_path}")
    print(f"Done. Wrote audit report to {output_path}")


if __name__ == "__main__":
    main()
