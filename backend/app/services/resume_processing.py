from datetime import datetime, timezone

from sqlalchemy.orm import Session

#from app.models.candidate import Candidate
from app.services.candidate_service import resolve_candidate
 
from app.models.resume import ExtractionStatus, Resume
from app.services.text_cleaner import clean_text
from app.services.text_extractor import extract_text
from app.services.resume_ai_service import (
    build_resume_profile,
    extract_resume_profile,
)
from app.services.resume_persistence import persist_resume_profile


def process_resume(
    resume: Resume,
    db: Session,
) -> Resume:
    resume.extraction_status = ExtractionStatus.PROCESSING
    db.commit()
    db.refresh(resume)

    try:
        raw_text = extract_text(
            file_path=resume.storage_path,
            file_type=resume.file_type,
        )

        cleaned_text = clean_text(raw_text)

        if not cleaned_text.strip():
            raise ValueError(
                "No text could be extracted from the resume."
            )

        resume.raw_text = cleaned_text

        extracted_data = extract_resume_profile(
            resume_text=cleaned_text,
        )

        profile = build_resume_profile(
            resume=resume,
            extracted_data=extracted_data,
        )

        

        email = profile.identity.email

        if not email:
            raise ValueError(
                "No email address could be extracted from the resume. "
                "The candidate cannot be identified automatically."
            )

        normalized_email = email.strip().lower()

        candidate = resolve_candidate(
            db=db,
            full_name=profile.identity.full_name,
            email=profile.identity.email,
        )

        resume.candidate_id = candidate.id

        db.flush()
        persist_resume_profile(
            db=db,
            profile=profile,
            candidate=candidate,
        )

        resume.extraction_timestamp = datetime.now(timezone.utc)
        resume.extraction_status = ExtractionStatus.COMPLETED

        db.commit()
        db.refresh(resume)

        return resume

    except Exception:
        resume.extraction_status = ExtractionStatus.FAILED

        db.commit()
        db.refresh(resume)

        raise