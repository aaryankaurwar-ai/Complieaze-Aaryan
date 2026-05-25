import pandas as pd

def create_static_pivot(df, index_cols, value_col):
    # Group by all indices
    grouped = df.groupby(index_cols, as_index=False)[value_col].sum()
    
    # Sort
    grouped = grouped.sort_values(index_cols, na_position="last")
    
    output_rows = []
    
    if len(index_cols) >= 1:
        primary_col = index_cols[0]
        
        # Iterate and do sub-totals
        current_primary = None
        primary_sum = 0
        
        last_indices = {col: None for col in index_cols}
        
        for _, row in grouped.iterrows():
            primary_val = row[primary_col]
            
            if current_primary is not None and primary_val != current_primary:
                # Add subtotal
                subtotal_row = {col: "" for col in index_cols}
                subtotal_row[primary_col] = f"{current_primary} Total"
                subtotal_row[value_col] = primary_sum
                subtotal_row["_is_subtotal"] = True
                output_rows.append(subtotal_row)
                
                # Reset
                primary_sum = 0
                last_indices = {col: None for col in index_cols}
            
            current_primary = primary_val
            primary_sum += row[value_col]
            
            # Format row
            new_row = {"_is_subtotal": False}
            new_row[value_col] = row[value_col]
            
            for i, col in enumerate(index_cols):
                if row[col] == last_indices[col] and i < len(index_cols) - 1:
                    new_row[col] = "" # Blank if duplicated
                else:
                    new_row[col] = row[col]
                    last_indices[col] = row[col]
                    
            output_rows.append(new_row)
            
        # Last subtotal
        if current_primary is not None:
             subtotal_row = {col: "" for col in index_cols}
             subtotal_row[primary_col] = f"{current_primary} Total"
             subtotal_row[value_col] = primary_sum
             subtotal_row["_is_subtotal"] = True
             output_rows.append(subtotal_row)
             
    return pd.DataFrame(output_rows)

data = pd.DataFrame({
    "username": ["a", "a", "a", "b", "b"],
    "LoB": ["ABFL", "ABFL", "ABFL", "ABFL", "ABFL"],
    "command": ["action", "circular", "compliance", "action", "circular"],
    "count": [7, 6, 3, 1, 1]
})

out = create_static_pivot(data, ["username", "LoB", "command"], "count")
print(out)
