from pathlib import Path
from uuid import uuid4

from fastapi import UploadFile
from sqlalchemy.orm import Session

from app.models.resume import ExtractionStatus, Resume


UPLOAD_DIR = Path("storage/resumes")

ALLOWED_FILE_TYPES = {
    "application/pdf": "pdf",
    "application/vnd.openxmlformats-officedocument.wordprocessingml.document": "docx",
}

MAX_FILE_SIZE = 10 * 1024 * 1024  # 10 MB


def save_resume(
    file: UploadFile,
    candidate_id: int | None,
    db: Session,
    batch_id: int | None = None,
) -> Resume:
    if file.content_type not in ALLOWED_FILE_TYPES:
        raise ValueError("Only PDF and DOCX files are supported.")

    if not file.filename:
        raise ValueError("Filename is required.")

    file_data = file.file.read()

    if len(file_data) > MAX_FILE_SIZE:
        raise ValueError("File size must not exceed 10 MB.")

    UPLOAD_DIR.mkdir(parents=True, exist_ok=True)

    extension = ALLOWED_FILE_TYPES[file.content_type]
    stored_filename = f"{uuid4()}.{extension}"
    storage_path = UPLOAD_DIR / stored_filename

    try:
        with storage_path.open("wb") as destination:
            destination.write(file_data)

        resume = Resume(
            candidate_id=candidate_id,
            batch_id=batch_id,
            original_filename=file.filename,
            file_type=extension,
            file_size=len(file_data),
            storage_path=str(storage_path),
            extraction_status=ExtractionStatus.UPLOADED,
        )

        db.add(resume)
        db.commit()
        db.refresh(resume)

        return resume

    except Exception:
        db.rollback()

        if storage_path.exists():
            storage_path.unlink()

        raise