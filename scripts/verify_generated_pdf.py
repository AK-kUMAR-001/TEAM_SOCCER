from pypdf import PdfReader

pdf_path = r"d:\TeamTrack-main\documentation\TeamTrack_Project_Documentation.pdf"
reader = PdfReader(pdf_path)
total_pages = len(reader.pages)

print(f"Total Pages: {total_pages}")
for i in range(24, 30):
    print(f"--- Page {i+1} Abstract ---")
    page = reader.pages[i]
    text = page.extract_text()
    print(text[:200] + "...")
