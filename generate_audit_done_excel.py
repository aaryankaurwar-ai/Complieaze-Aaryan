import argparse
from pathlib import Path
from shutil import copyfile

import pandas as pd
from openpyxl import load_workbook
from openpyxl.styles import Font


BASE_DIR = Path(__file__).resolve().parent
OUTPUT_PATH = BASE_DIR / "audit_output.xlsx"


def load_sheet(file_path, primary_name, *fallback_names):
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
        description="Generate audit summaries from a Complieaze usage workbook."
    )
    parser.add_argument(
        "input_file",
        nargs="?",
        help="Optional path to the input Excel workbook.",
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
    return parser.parse_args()


def detect_input_file(base_dir, report_type=None):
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
            "No matching Complieaze workbook found in the current folder."
        )

    return unique_matches[0]


def resolve_paths():
    args = parse_args()
    input_path = (
        Path(args.input_file).expanduser().resolve()
        if args.input_file
        else detect_input_file(BASE_DIR, report_type=args.type)
    )
    output_path = Path(args.output).expanduser().resolve() if args.output else OUTPUT_PATH
    return input_path, output_path


def load_optional_sheet(file_path, primary_name, *fallback_names):
    try:
        return load_sheet(file_path, primary_name, *fallback_names)
    except ValueError:
        return None


def require_columns(df, sheet_name, required_columns):
    missing_columns = [column for column in required_columns if column not in df.columns]
    if missing_columns:
        raise ValueError(
            f"Sheet '{sheet_name}' is missing required columns: {missing_columns}. "
            f"Found columns: {list(df.columns)}"
        )


def normalize_lob_column(df):
    if "LoB" in df.columns:
        return df.copy()
    if "lob" in df.columns:
        return df.rename(columns={"lob": "LoB"})
    return df.copy()


def normalize_username_key(series):
    return series.astype(str).str.strip().str.lower()


def build_user_reference(usr_df):
    ref = usr_df.rename(columns={"user_name": "display_username"}).copy()
    ref["username_key"] = normalize_username_key(ref["display_username"])
    return ref[["username_key", "display_username", "LoB"]].drop_duplicates("username_key")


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
    row_cursor = start_row

    if include_header:
        for col_offset, column_name in enumerate(df.columns):
            cell = worksheet.cell(row=row_cursor, column=start_col + col_offset, value=column_name)
            if make_header_bold:
                cell.font = Font(bold=True)
        row_cursor += 1

    for row_values in df.itertuples(index=False, name=None):
        for col_offset, value in enumerate(row_values):
            worksheet.cell(row=row_cursor, column=start_col + col_offset, value=value)
        row_cursor += 1


def populate_summary_sheet(worksheet, summary_rows):
    worksheet["A2"] = "Cumulative Usage Stats Summary "
    worksheet["A2"].font = Font(bold=True)

    for row_index, (metric, value) in enumerate(summary_rows, start=3):
        worksheet.cell(row=row_index, column=1, value=metric)
        value_cell = worksheet.cell(row=row_index, column=2, value=value)
        value_cell.font = Font(bold=True)


def main():
    input_path, output_path = resolve_paths()

    useraudit_raw = normalize_lob_column(load_sheet(input_path, "useraudit_raw_dump"))
    checklist_raw = load_sheet(input_path, "chklist_raw_dump", "chklst_raw_dump")
    rcm_raw = normalize_lob_column(load_sheet(input_path, "rcm_raw_dump"))
    usr_raw = normalize_lob_column(load_sheet(input_path, "usr_raw_dump"))
    existing_doc_upload = load_optional_sheet(input_path, "document_upload_audit")

    require_columns(useraudit_raw, "useraudit_raw_dump", ["username", "LoB", "command", "count"])
    require_columns(
        checklist_raw,
        "chklist_raw_dump",
        ["username", "LoB", "regulator_name", "count"],
    )
    require_columns(rcm_raw, "rcm_raw_dump", ["username", "LoB", "regulator_name", "count"])
    require_columns(usr_raw, "usr_raw_dump", ["user_name", "LoB", "invitation_status"])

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

    documents_uploaded_total = extract_document_upload_total(existing_doc_upload)
    if documents_uploaded_total is None:
        documents_uploaded_total = count_command_total(useraudit_raw, "upload_docs")

    summary_rows = [
        ("Total Users configured", int(usr_raw["user_name"].count())),
        ("Total Users accepted Invite", int((usr_raw["invitation_status"] == "Accepted").sum())),
        ("No. of users logged in", int(useraudit_raw["username"].nunique())),
        ("Total Checklist generated ", int(checklist_raw["count"].sum())),
        ("Total Document pairs Compared", count_command_total(useraudit_raw, "comparedoc")),
        ("Total Documents browsed ", count_command_total(useraudit_raw, "browse_document")),
        (
            "Total Circulars accessed for Q & A",
            count_command_total(useraudit_raw, "circular"),
        ),
        (
            "Total Changes in documentes referred to ",
            count_command_total(useraudit_raw, "changes"),
        ),
        (
            "Total References in documentes referred to ",
            count_command_total(useraudit_raw, "references"),
        ),
        ("Total documents uploaded ", documents_uploaded_total),
        ("Total RCM generated ", int(rcm_raw["count"].sum())),
    ]

    copyfile(input_path, output_path)
    workbook = load_workbook(output_path)

    userwise_ws = workbook["User wise count"]
    clear_sheet_values(userwise_ws)
    write_dataframe_to_sheet(userwise_ws, useraudit_summary)

    command_ws = workbook["useraudit_sum_up"]
    clear_sheet_values(command_ws)
    write_dataframe_to_sheet(command_ws, command_summary)

    checklist_ws = workbook["LOB wise chklst count"]
    clear_sheet_values(checklist_ws, start_row=2)
    write_dataframe_to_sheet(checklist_ws, checklist_summary, start_row=2)

    summary_ws = workbook["Summary"]
    clear_sheet_values(summary_ws, start_row=2, start_col=1)
    populate_summary_sheet(summary_ws, summary_rows)

    workbook.save(output_path)
    print(f"Input workbook: {input_path}")
    print(f"Done. Wrote audit report to {output_path}")


if __name__ == "__main__":
    main()
