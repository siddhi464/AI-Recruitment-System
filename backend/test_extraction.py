from pathlib import Path

from app.services.text_cleaner import clean_resume_text
from app.services.text_extractor import extract_text


resume_path = Path(r"C:\Users\vaidy\Downloads\Siddhi Vaidya 2026 Resume (1).pdf")

text = extract_text(
    file_path=str(resume_path),
    file_type="pdf",
)

cleaned_text = clean_resume_text(text)

print("=" * 80)
print(cleaned_text)
print("=" * 80)

print(f"Characters extracted: {len(cleaned_text)}")