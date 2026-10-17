from datetime import datetime, timezone

from sqlalchemy.orm import Session
from app.services.consistency.service import run_consistency_checks
from app.services.consistency.service import run_consistency_checks
from app.services.ai_service import AIServiceError
from app.services.candidate_service import resolve_resume_candidate
from app.models.job_application import (
    JobApplication,
    JobApplicationStatus,
)
from app.services.embedding_generation_service import EmbeddingGenerationService
from app.models.resume import ExtractionStatus, Resume
from app.services.text_cleaner import clean_text
from app.services.text_extractor import extract_text
from app.services.resume_ai_service import (
    build_resume_profile,
    extract_resume_profile,
)
from app.services.resume_persistence import persist_resume_profile
from app.services.consistency.service import run_consistency_checks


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

        candidate, preserve_candidate_identity = resolve_resume_candidate(
            db=db,
            candidate_id=resume.candidate_id,
            full_name=profile.identity.full_name,
            email=profile.identity.email,
        )

        resume.candidate_id = candidate.id

        db.flush()

        # If this resume belongs to a job-specific batch,
        # create the corresponding job application.
        if resume.batch_id is not None:
            batch = resume.batch

            if batch is not None and batch.job_id is not None:
                existing_application = db.query(JobApplication).filter(
                    JobApplication.job_id == batch.job_id,
                    JobApplication.candidate_id == candidate.id,
                ).first()

                if existing_application is None:
                    application = JobApplication(
                        job_id=batch.job_id,
                        candidate_id=candidate.id,
                        resume_id=resume.id,
                        status=JobApplicationStatus.APPLIED,
                    )

                    db.add(application)

        persist_resume_profile(
            db=db,
            profile=profile,
            candidate=candidate,
            preserve_candidate_identity=preserve_candidate_identity,
        )

        # ---------------------------------------------------------
        # Resume consistency checks
        # ---------------------------------------------------------
        # Run after the structured profile has been persisted so
        # both deterministic and AI-assisted checks operate on the
        # final normalized ResumeProfile.
        #
        # Consistency flags are advisory only. A failure in the
        # consistency checker should not cause an otherwise valid
        # resume extraction to fail.
        try:
            run_consistency_checks(
                db=db,
                resume=resume,
                profile=profile,
            )
        except Exception:
            # Do not fail resume processing because the consistency
            # checker itself failed.
            print(f"CONSISTENCY CHECK FAILED: {type(exc).__name__}: {exc}")
            pass

        # Generate the candidate embedding only after the complete
        # structured candidate profile has been persisted.
        embedding_service = EmbeddingGenerationService()

        embedding_service.generate_candidate_embedding(
            db=db,
            candidate=candidate,
        )

        resume.extraction_timestamp = datetime.now(timezone.utc)
        resume.extraction_status = ExtractionStatus.COMPLETED

        db.commit()
        db.refresh(resume)

        return resume

    except AIServiceError:
        # -----------------------------------------------------
        # Temporary AI/provider failure
        #
        # Do NOT mark the resume as FAILED.
        # Celery will decide whether to retry.
        # -----------------------------------------------------

        resume.extraction_status = ExtractionStatus.PROCESSING

        db.commit()
        db.refresh(resume)

        raise

    except Exception:
        # -----------------------------------------------------
        # Permanent processing failure
        #
        # Examples:
        # - No extractable text
        # - Missing email
        # - Invalid AI response
        # - Database/persistence validation error
        # -----------------------------------------------------

        resume.extraction_status = ExtractionStatus.FAILED

        db.commit()
        db.refresh(resume)

        raise