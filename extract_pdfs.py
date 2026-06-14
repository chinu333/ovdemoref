import PyPDF2
import os

docs_dir = r'c:\ATLData\Engagements\3D Systems\ovdemo\docs'
pdf_files = [f for f in os.listdir(docs_dir) if f.endswith('.pdf')]

for pdf_file in pdf_files:
    filepath = os.path.join(docs_dir, pdf_file)
    sep = "=" * 80
    print(f"\n{sep}")
    print(f"FILE: {pdf_file}")
    print(f"{sep}")
    try:
        reader = PyPDF2.PdfReader(filepath)
        for i, page in enumerate(reader.pages):
            text = page.extract_text()
            if text and text.strip():
                print(f"\n--- Page {i+1} ---")
                print(text)
    except Exception as e:
        print(f"Error: {e}")
