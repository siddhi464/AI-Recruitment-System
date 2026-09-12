from app.celery_app import celery_app
from app.database import SessionLocal

from app.models.resume import ExtractionStatus, Resume
from app.models.resume_batch import ResumeBatch, ResumeBatchStatus

from app.services.ai_service import AIServiceError
from app.services.resume_processing import process_resume


MAX_AI_RETRIES = 3
INITIAL_RETRY_DELAY = 30


def update_batch_status(db, batch_id: int) -> None:
    batch = db.get(ResumeBatch, batch_id)

    if batch is None:
        return

    resumes = (
        db.query(Resume)
        .filter(Resume.batch_id == batch_id)
        .all()
    )

    if not resumes:
        batch.status = ResumeBatchStatus.FAILED
        db.commit()
        return

    completed_count = sum(
        1
        for resume in resumes
        if resume.extraction_status == ExtractionStatus.COMPLETED
    )

    failed_count = sum(
        1
        for resume in resumes
        if resume.extraction_status == ExtractionStatus.FAILED
    )

    processing_count = sum(
        1
        for resume in resumes
        if resume.extraction_status == ExtractionStatus.PROCESSING
    )

    uploaded_count = sum(
        1
        for resume in resumes
        if resume.extraction_status == ExtractionStatus.UPLOADED
    )

    finished_count = completed_count + failed_count

    if finished_count == len(resumes):
        if failed_count == 0:
            batch.status = ResumeBatchStatus.COMPLETED

        elif completed_count == 0:
            batch.status = ResumeBatchStatus.FAILED

        else:
            batch.status = ResumeBatchStatus.PARTIALLY_COMPLETED

    elif processing_count > 0 or uploaded_count > 0:
        batch.status = ResumeBatchStatus.PROCESSING

    db.commit()


@celery_app.task(
    bind=True,
    max_retries=MAX_AI_RETRIES,
)
def process_resume_task(self, resume_id: int) -> dict:
    db = SessionLocal()

    try:
        resume = db.get(Resume, resume_id)

        if resume is None:
            return {
                "status": "failed",
                "resume_id": resume_id,
                "error": "Resume not found",
            }

        # ---------------------------------------------------------
        # IDEMPOTENCY CHECK
        # ---------------------------------------------------------
        # If this task was delivered again after the resume was
        # already successfully processed, do nothing.
        if resume.extraction_status == ExtractionStatus.COMPLETED:
            return {
                "status": "already_completed",
                "resume_id": resume_id,
            }

        # ---------------------------------------------------------
        # CLAIM THE RESUME
        # ---------------------------------------------------------
        # Only one worker should be allowed to move a resume from
        # UPLOADED -> PROCESSING.
        #
        # The conditional UPDATE prevents two workers from both
        # claiming the same resume.
        #
        # We do this directly in SQL rather than:
        #
        #     resume.extraction_status = PROCESSING
        #
        # because that approach has a race condition.
        updated_rows = (
            db.query(Resume)
            .filter(
                Resume.id == resume_id,
                Resume.extraction_status == ExtractionStatus.UPLOADED,
            )
            .update(
                {
                    Resume.extraction_status:
                        ExtractionStatus.PROCESSING,
                },
                synchronize_session=False,
            )
        )

        db.commit()

        if updated_rows == 0:
            # Another worker may already be processing this resume,
            # or it may have completed while this task was starting.
            db.refresh(resume)

            if resume.extraction_status == ExtractionStatus.COMPLETED:
                return {
                    "status": "already_completed",
                    "resume_id": resume_id,
                }

            if resume.extraction_status == ExtractionStatus.PROCESSING:
                return {
                    "status": "already_processing",
                    "resume_id": resume_id,
                }

            # If the state is something unexpected, don't process
            # the resume concurrently.
            return {
                "status": "not_claimed",
                "resume_id": resume_id,
                "extraction_status": str(
                    resume.extraction_status
                ),
            }

        # ---------------------------------------------------------
        # PROCESS
        # ---------------------------------------------------------
        #
        # process_resume() currently sets PROCESSING itself.
        # Since we already claimed the resume above, this is safe.
        #
        process_resume(
            resume=resume,
            db=db,
        )

        if resume.batch_id is not None:
            update_batch_status(
                db=db,
                batch_id=resume.batch_id,
            )

        return {
            "status": "completed",
            "resume_id": resume_id,
        }

    except AIServiceError as exc:
        # AIServiceError means the AI provider layer exhausted
        # its configured model attempts and fallbacks.
        #
        # Celery gets another chance.
        if self.request.retries < MAX_AI_RETRIES:
            retry_delay = (
                INITIAL_RETRY_DELAY
                * (2 ** self.request.retries)
            )

            try:
                resume = db.get(Resume, resume_id)

                if resume is not None:
                    resume.extraction_status = (
                        ExtractionStatus.PROCESSING
                    )
                    db.commit()

            except Exception:
                db.rollback()

            raise self.retry(
                exc=exc,
                countdown=retry_delay,
            )

        # All Celery retries exhausted.
        try:
            resume = db.get(Resume, resume_id)

            if resume is not None:
                resume.extraction_status = (
                    ExtractionStatus.FAILED
                )
                db.commit()

                if resume.batch_id is not None:
                    update_batch_status(
                        db=db,
                        batch_id=resume.batch_id,
                    )

        except Exception:
            db.rollback()

        return {
            "status": "failed",
            "resume_id": resume_id,
            "error": (
                "AI processing failed after "
                f"{MAX_AI_RETRIES} retries: {exc}"
            ),
        }

    except Exception as exc:
        try:
            resume = db.get(Resume, resume_id)

            if resume is not None:
                resume.extraction_status = (
                    ExtractionStatus.FAILED
                )
                db.commit()

                if resume.batch_id is not None:
                    update_batch_status(
                        db=db,
                        batch_id=resume.batch_id,
                    )

        except Exception:
            db.rollback()

        return {
            "status": "failed",
            "resume_id": resume_id,
            "error": str(exc),
        }

    finally:
        db.close()