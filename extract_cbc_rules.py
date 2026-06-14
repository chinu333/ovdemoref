import PyPDF2
import openpyxl
import os
import sys

sys.stdout.reconfigure(encoding='utf-8', errors='replace')

workshop_dir = r'C:\ATLData\Engagements\3D Systems\Order Validation\Order Validation Microsoft Workshop\Microsoft Workshop'

# --- Materials CBC ---
print("="*80)
print("MATERIALS CBC")
print("="*80)
mat_path = os.path.join(workshop_dir, 'Materials CBC.pdf')
if os.path.exists(mat_path):
    reader = PyPDF2.PdfReader(mat_path)
    for i, page in enumerate(reader.pages):
        text = page.extract_text()
        if text and text.strip():
            print(f"\n--- Page {i+1} ---")
            print(text)
else:
    print(f"NOT FOUND: {mat_path}")

# --- Spares CBC ---
print("\n" + "="*80)
print("SPARES CBC")
print("="*80)
sp_path = os.path.join(workshop_dir, 'Spares CBC.pdf')
if os.path.exists(sp_path):
    reader = PyPDF2.PdfReader(sp_path)
    for i, page in enumerate(reader.pages):
        text = page.extract_text()
        if text and text.strip():
            print(f"\n--- Page {i+1} ---")
            print(text)
else:
    print(f"NOT FOUND: {sp_path}")

# --- Service-Contracts CBC ---
print("\n" + "="*80)
print("SERVICE-CONTRACTS CBC")
print("="*80)
svc_path = os.path.join(workshop_dir, 'Service-Contracts CBC.xlsm')
if os.path.exists(svc_path):
    wb = openpyxl.load_workbook(svc_path, read_only=True, keep_vba=False)
    for sheet_name in wb.sheetnames:
        print(f"\n--- Sheet: {sheet_name} ---")
        ws = wb[sheet_name]
        for row in ws.iter_rows(values_only=True):
            vals = [str(v) if v is not None else "" for v in row]
            line = " | ".join(vals)
            if line.strip().replace("|", "").strip():
                print(line)
    wb.close()
else:
    print(f"NOT FOUND: {svc_path}")
