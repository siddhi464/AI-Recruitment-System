from fastapi import (
    APIRouter,
    Depends,
    File,
    HTTPException,
    UploadFile,
    status,
)
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.job_document import JobDocument
from app.schemas.job import (
    ExperienceRange,
    JobConfirm,
    JobCreate,
    JobDocumentUploadResponse,
    JobExtractionResponse,
    JobResponse,
    SalaryRange,
    JobDetailResponse,
    JobListItem,
    JobStatus,
    JobUpdate,
)

from app.services.job_ai_service import extract_job_data
from app.services.ai_service import AIServiceError
from app.services.job_document_service import save_job_document
from app.services.job_persistence import (
    persist_job,
    update_job,
)
from app.services.text_cleaner import clean_text
from app.services.text_extractor import extract_text
from app.models.job import Job
from app.models.job_education import JobEducation
from app.models.job_document import JobDocument
from app.models.job_requirement import JobRequirement
from app.models.job_skill import JobSkill

router = APIRouter(
    prefix="/jobs",
    tags=["Jobs"],
)


def build_job_response(job) -> JobResponse:
    """
    Convert a Job SQLAlchemy model into the API response schema.
    """

    return JobResponse(
        id=job.id,
        source_document_id=job.source_document_id,
        title=job.title,
        department=job.department,
        location=job.location,
        employment_type=job.employment_type,
        experience=ExperienceRange(
            minimum_years=job.min_experience_years,
            maximum_years=job.max_experience_years,
        ),
        salary=SalaryRange(
            minimum=job.salary_min,
            maximum=job.salary_max,
            currency=job.salary_currency,
        ),
        work_authorization=job.work_authorization,
        number_of_openings=job.number_of_openings,
        description=job.description,
        status=job.status,
        created_at=job.created_at,
        updated_at=job.updated_at,
    )

# ---------------------------------------------------------
# List Jobs
# ---------------------------------------------------------

@router.get(
    "",
    response_model=list[JobListItem],
)
def list_jobs(
    db: Session = Depends(get_db),
):
    jobs = (
        db.query(Job)
        .order_by(Job.created_at.desc())
        .all()
    )

    return [
        JobListItem(
            id=job.id,
            title=job.title,
            department=job.department,
            location=job.location,
            employment_type=job.employment_type,
            experience=ExperienceRange(
                minimum_years=job.min_experience_years,
                maximum_years=job.max_experience_years,
            ),
            status=job.status,
            created_at=job.created_at,
        )
        for job in jobs
    ]

# ---------------------------------------------------------
# Get Job Details
# ---------------------------------------------------------

@router.get(
    "/{job_id}",
    response_model=JobDetailResponse,
)
def get_job(
    job_id: int,
    db: Session = Depends(get_db),
):
    job = (
        db.query(Job)
        .filter(Job.id == job_id)
        .first()
    )

    if job is None:
        raise HTTPException(
            status_code=404,
            detail="Job not found.",
        )

    skills = (
        db.query(JobSkill)
        .filter(JobSkill.job_id == job.id)
        .all()
    )

    education = (
        db.query(JobEducation)
        .filter(JobEducation.job_id == job.id)
        .all()
    )

    requirements = (
        db.query(JobRequirement)
        .filter(JobRequirement.job_id == job.id)
        .all()
    )

    return JobDetailResponse(
        id=job.id,
        source_document_id=job.source_document_id,
        title=job.title,
        department=job.department,
        location=job.location,
        employment_type=job.employment_type,
        experience=ExperienceRange(
            minimum_years=job.min_experience_years,
            maximum_years=job.max_experience_years,
        ),
        salary=SalaryRange(
            minimum=job.salary_min,
            maximum=job.salary_max,
            currency=job.salary_currency,
        ),
        work_authorization=job.work_authorization,
        number_of_openings=job.number_of_openings,
        description=job.description,
        status=job.status,
        created_at=job.created_at,
        updated_at=job.updated_at,
        skills=[
            {
                "name": skill.name,
                "normalized_name": skill.normalized_name,
                "requirement_type": skill.requirement_type,
                "importance": skill.importance,
            }
            for skill in skills
        ],
        education=[
            {
                "degree": item.degree,
                "field_of_study": item.field_of_study,
                "minimum_level": item.minimum_level,
                "required": item.required,
            }
            for item in education
        ],
        responsibilities=[
            {
                "content": item.content,
                "required": item.required,
            }
            for item in requirements
            if item.requirement_type == "responsibility"
        ],
        qualifications=[
            {
                "content": item.content,
                "required": item.required,
            }
            for item in requirements
            if item.requirement_type == "qualification"
        ],
        benefits=[
            {
                "content": item.content,
                "required": item.required,
            }
            for item in requirements
            if item.requirement_type == "benefit"
        ],
    )
# ---------------------------------------------------------
# Update Job
# ---------------------------------------------------------

@router.put(
    "/{job_id}",
    response_model=JobResponse,
)
def update_existing_job(
    job_id: int,
    job_data: JobUpdate,
    db: Session = Depends(get_db),
):
    job = (
        db.query(Job)
        .filter(Job.id == job_id)
        .first()
    )

    if job is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Job not found.",
        )

    try:
        updated_job = update_job(
            db=db,
            job=job,
            job_data=job_data,
        )

        response = build_job_response(
            updated_job
        )

        db.commit()

        return response

    except Exception:
        db.rollback()
        raise
# ---------------------------------------------------------
# Manual Job Creation
# ---------------------------------------------------------

@router.post(
    "",
    response_model=JobResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_job(
    job_data: JobCreate,
    db: Session = Depends(get_db),
):
    try:

        job = persist_job(
            db=db,
            job_data=job_data,
            status=job_data.status,
        )

        response = build_job_response(job)

        db.commit()

        return response

    except Exception:
        db.rollback()
        raise

# ---------------------------------------------------------
# JD Upload
# ---------------------------------------------------------

@router.post(
    "/upload",
    response_model=JobDocumentUploadResponse,
    status_code=status.HTTP_201_CREATED,
)
def upload_job_description(
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
):
    try:
        document, extracted_text = save_job_document(
            db=db,
            file=file,
        )

    except ValueError as exc:
        raise HTTPException(
            status_code=400,
            detail=str(exc),
        )

    return JobDocumentUploadResponse(
        document_id=document.id,
        original_filename=document.original_filename,
        file_type=document.file_type,
        file_size=document.file_size,
        extracted_text_length=len(extracted_text),
    )


# ---------------------------------------------------------
# JD Upload + AI Extraction
# ---------------------------------------------------------

@router.post(
    "/upload/extract",
    response_model=JobExtractionResponse,
    status_code=status.HTTP_201_CREATED,
)
def upload_and_extract_job_description(
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
):
    try:
        document, extracted_text = save_job_document(
            db=db,
            file=file,
        )

        job_data = extract_job_data(
            extracted_text
        )

    except AIServiceError:
        db.rollback()

        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail={
                "code": "AI_SERVICE_UNAVAILABLE",
                "message": (
                    "The AI extraction service is temporarily "
                    "unavailable. Please try again in a few minutes."
                ),
            },
        )

    except ValueError as exc:
        db.rollback()

        print(
            "JOB EXTRACTION ERROR:",
            repr(exc),
        )

        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(exc),
        )

    return JobExtractionResponse(
        document_id=document.id,
        original_filename=document.original_filename,
        extracted_text_length=len(extracted_text),
        job=job_data,
    )

# ---------------------------------------------------------
# Confirm AI-Extracted Job
# ---------------------------------------------------------

@router.post(
    "/confirm",
    response_model=JobResponse,
    status_code=status.HTTP_201_CREATED,
)
def confirm_extracted_job(
    confirmation: JobConfirm,
    db: Session = Depends(get_db),
):
    document = (
        db.query(JobDocument)
        .filter(
            JobDocument.id == confirmation.document_id
        )
        .first()
    )

    if document is None:
        raise HTTPException(
            status_code=404,
            detail="Job document not found.",
        )

    try:
        extracted_text = extract_text(
            document.storage_path,
            document.file_type,
        )

        cleaned_text = clean_text(
            extracted_text
        )

    except Exception as exc:
        raise HTTPException(
            status_code=400,
            detail=f"Unable to process job document: {exc}",
        )

    try:
        job = persist_job(
            db=db,
            job_data=confirmation.job,
            raw_text=cleaned_text,
            source_document_id=document.id,
            status = confirmation.job.status,
        )

        response = build_job_response(job)

        db.commit()

        return response

    except Exception:
        db.rollback()
        raise

    

