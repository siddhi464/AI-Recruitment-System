from pathlib import Path
from uuid import uuid4

from fastapi import UploadFile
from sqlalchemy.orm import Session

from app.models.job_document import JobDocument
from app.services.text_cleaner import clean_text
from app.services.text_extractor import extract_text


ALLOWED_EXTENSIONS = {".pdf", ".docx"}

UPLOAD_DIR = Path("storage/job_documents")


def save_job_document(
    db: Session,
    file: UploadFile,
) -> tuple[JobDocument, str]:
    """
    Save an uploaded JD, create its document record,
    extract the text, and clean the extracted text.

    Returns:
        (JobDocument, cleaned_text)
    """

    filename = file.filename or ""

    extension = Path(filename).suffix.lower()

    if extension not in ALLOWED_EXTENSIONS:
        raise ValueError(
            "Only PDF and DOCX files are supported."
        )

    UPLOAD_DIR.mkdir(
        parents=True,
        exist_ok=True,
    )

    document_id = uuid4()

    stored_filename = f"{document_id}{extension}"

    storage_path = UPLOAD_DIR / stored_filename

    file_content = file.file.read()

    if not file_content:
        raise ValueError(
            "Uploaded file is empty."
        )

    storage_path.write_bytes(file_content)

    try:
        extracted_text = extract_text(
            str(storage_path),
            extension.lstrip("."),
        )

        cleaned_text = clean_text(
            extracted_text
        )

    except Exception:
        storage_path.unlink(
            missing_ok=True
        )
        raise

    if not cleaned_text.strip():
        storage_path.unlink(
            missing_ok=True
        )

        raise ValueError(
            "Could not extract readable text from the uploaded JD."
        )

    document = JobDocument(
        id=document_id,
        original_filename=filename,
        file_type=extension.lstrip("."),
        file_size=len(file_content),
        storage_path=str(storage_path),
    )

    db.add(document)
    db.commit()
    db.refresh(document)

    return document, cleaned_text