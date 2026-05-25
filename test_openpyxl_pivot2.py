from openpyxl import Workbook
import openpyxl

wb = Workbook()
ws = wb.active
ws.title = "Data"
data = [
    ['User', 'System', 'Size'],
    ['Aly', 'Mac', 10],
    ['Aly', 'Win', 20],
    ['Bob', 'Mac', 15],
]
for row in data:
    ws.append(row)

ws2 = wb.create_sheet("Pivot")

try:
    from openpyxl.pivot.table import TableDefinition, PivotTable
    print("Found PivotTable")
    print(dir(ws2))
    # Does ws2 have add_pivot_table?
    has_method = hasattr(ws2, 'add_pivot_table')
    print("Has add_pivot_table?", has_method)
except Exception as e:
    print("Error:", e)

wb.save("test_pivot_openpyxl.xlsx")

