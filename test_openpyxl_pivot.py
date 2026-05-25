from openpyxl import Workbook
from openpyxl.pivot.table import TableDefinition
from openpyxl.pivot.cache import CacheDefinition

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

# Let me search how to do this. I'll search web instead.
