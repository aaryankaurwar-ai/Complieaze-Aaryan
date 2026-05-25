import xlsxwriter

workbook = xlsxwriter.Workbook('test_pivot.xlsx')
worksheet1 = workbook.add_worksheet('Data')
worksheet2 = workbook.add_worksheet('Pivot')

data = [
    ['username', 'LoB', 'command', 'count'],
    ['user1', 'IT', 'cmd1', 10],
    ['user1', 'IT', 'cmd2', 5],
    ['user2', 'Sales', 'cmd1', 8],
]
for row_num, row_data in enumerate(data):
    worksheet1.write_row(row_num, 0, row_data)

worksheet2.add_pivot_table({
    'data_sheet': 'Data',
    'data_range': 'A1:D4',
    'rows': ['username', 'LoB', 'command'],
    'data': [
        {'source': 'count', 'function': 'sum', 'name': 'SUM of count'}
    ]
})

workbook.close()
print("Done")
