from pypdf import PdfReader
import os

pdf_path = r"d:\TeamTrack-main\documentation\AKSHAYA S REPORT FINAL.pdf"
output_path = r"d:\TeamTrack-main\documentation\sample_text_extract.txt"

reader = PdfReader(pdf_path)
total_pages = len(reader.pages)

with open(output_path, "w", encoding="utf-8") as f:
    f.write(f"Total Pages: {total_pages}\n\n")
    # Extract first 3 pages and last 2 pages
    for i in list(range(min(3, total_pages))) + list(range(max(0, total_pages-2), total_pages)):
        f.write(f"--- Page {i+1} ---\n")
        page = reader.pages[i]
        f.write(page.extract_text())
        f.write("\n\n")

print(f"Extraction complete. Total pages: {total_pages}")
