from app.database import SessionLocal
from app.models.resume import Resume
from app.services.resume_processing import process_resume


with SessionLocal() as db:

    resume = (
        db.query(Resume)
        .filter(
            Resume.extraction_status == "uploaded"
        )
        .order_by(Resume.id.desc())
        .first()
    )

    if resume is None:
        raise RuntimeError(
            "No uploaded resume found for processing."
        )

    print("=" * 80)
    print("Processing resume:")
    print(resume.id)
    print(resume.original_filename)
    print("=" * 80)

    processed_resume = process_resume(
        resume=resume,
        db=db,
    )

    print("=" * 80)
    print("PROCESSING COMPLETE")
    print("Resume ID:", processed_resume.id)
    print("Status:", processed_resume.extraction_status)
    print("Extraction timestamp:", processed_resume.extraction_timestamp)
    print("=" * 80)