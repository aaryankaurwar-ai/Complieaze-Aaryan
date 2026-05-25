import pandas as pd
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side

def write_static_pivot_to_sheet(worksheet, df, index_cols, value_col, sheet_title=None):
    # Step 1: Clean NaN
    for col in index_cols:
        df[col] = df[col].fillna("(blank)")

    # Step 2: Group
    grouped = df.groupby(index_cols, as_index=False)[value_col].sum()
    grouped = grouped.sort_values(index_cols, na_position="last")
    
    output_rows = []
    
    if len(index_cols) >= 1:
        primary_col = index_cols[0]
        current_primary = None
        primary_sum = 0
        last_indices = {col: None for col in index_cols}
        
        for _, row in grouped.iterrows():
            primary_val = row[primary_col]
            
            # Subtotal insertion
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
            
            # Normal row
            new_row = {"_is_subtotal": False, value_col: row[value_col]}
            for i, col in enumerate(index_cols):
                if row[col] == last_indices[col] and i < len(index_cols) - 1:
                    new_row[col] = "" # Blank if duplicated
                else:
                    new_row[col] = row[col]
                    last_indices[col] = row[col]
                    
            output_rows.append(new_row)
            
        # Last subtotal
        if current_primary is not None:
             sub_row = {col: "" for col in index_cols}
             sub_row[primary_col] = f"{current_primary} Total"
             sub_row[value_col] = primary_sum
             sub_row["_is_subtotal"] = True
             output_rows.append(sub_row)

    # Convert to df
    pivot_df = pd.DataFrame(output_rows)
    
    # Write to Excel
    thin_border = Border(
        left=Side(style="thin", color="D4D4D4"),
        right=Side(style="thin", color="D4D4D4"),
        top=Side(style="thin", color="D4D4D4"),
        bottom=Side(style="thin", color="D4D4D4")  # slightly lighter borders look more like real pivot
    )
    
    # Start writing
    start_row = 1
    if sheet_title:
        cell = worksheet.cell(row=start_row, column=1, value=sheet_title)
        cell.font = Font(bold=True)
        # Assuming sheet_title occupies the first row. The blank grey background?
        # Actually in ss 3: "LOB wise Checklist generation stats" is row 1
        # Then Row 2 is the header
        start_row = 2
        
    # Headers
    headers = index_cols + [f"SUM of {value_col}"]
    for col_idx, col_name in enumerate(headers, start=1):
        cell = worksheet.cell(row=start_row, column=col_idx, value=col_name)
        cell.font = Font(bold=True)
        cell.border = thin_border
    
    start_row += 1
    
    for _, row in pivot_df.iterrows():
        is_sub = row["_is_subtotal"]
        
        # Write values
        for col_idx, col_name in enumerate(index_cols, start=1):
            cell = worksheet.cell(row=start_row, column=col_idx, value=row[col_name])
            if is_sub:
                cell.font = Font(bold=True)
                
        # Write sum
        val_cell = worksheet.cell(row=start_row, column=len(index_cols) + 1, value=row[value_col])
        if is_sub:
            val_cell.font = Font(bold=True)
            
        start_row += 1

wb = Workbook()
data = pd.DataFrame({
    "username": ["a", "a", "a", "b", None],
    "LoB": ["ABFL", "ABFL", "ABFL", "ABFL", "ABFL"],
    "command": ["action", "circular", "compliance", "action", "circular"],
    "count": [7, 6, 3, 1, 1]
})
ws = wb.active
write_static_pivot_to_sheet(ws, data, ["username", "LoB", "command"], "count", "Test Title")
wb.save("test_pivot_styled.xlsx")
print("Saved")
