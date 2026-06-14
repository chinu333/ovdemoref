import openpyxl
import os

filepath = os.path.join(r'c:\ATLData\Engagements\3D Systems\ovdemo\docs', 'Service-Contracts CBC.xlsm')
wb = openpyxl.load_workbook(filepath, read_only=True, keep_vba=False)

for sheet_name in wb.sheetnames:
    ws = wb[sheet_name]
    print(f"\n{'='*80}")
    print(f"SHEET: {sheet_name}")
    print(f"{'='*80}")
    for row in ws.iter_rows(values_only=True):
        vals = [str(v) if v is not None else "" for v in row]
        line = " | ".join(vals)
        if line.strip().replace("|", "").strip():
            print(line)

wb.close()
