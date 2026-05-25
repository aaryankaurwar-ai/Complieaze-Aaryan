# TODO: Update generate_audit.py to read from reports_april folder

## Steps:
- [x] 1. Add --input-folder arg (default: ./reports_april)
- [x] 2. Replace pd.ExcelFile/load_sheet with pd.read_csv for each sheet CSV
- [x] 3. Create fresh audit_output.xlsx using pd.ExcelWriter
- [x] 4. Adapt summary sheet writing with pd DataFrame
- [x] 5. Remove old Excel copy/openpyxl sheet clearing/writing
- [x] 6. Add CSV existence/col validation
- [x] 7. Test: python generate_audit.py --input-folder ./reports_april

**Task complete: Updated generate_audit.py to read CSVs directly from reports_april folder instead of Excel dump.**

