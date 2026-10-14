import traceback
from pathlib import Path
from fastapi import (
    APIRouter,
    Depends,
    File,
    Form,
    HTTPException,
    UploadFile,
)
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session

from app.database import get_db

from app.models.candidate import Candidate
from app.models.job import Job
from app.models.resume import ExtractionStatus, Resume
from app.models.resume_batch import ResumeBatch, ResumeBatchStatus
from app.services.tasks.resume_tasks import process_resume_task
from app.models.professional_profile import ProfessionalProfile
from app.models.work_experience import WorkExperience
from app.models.education import Education
from app.models.project import Project
from app.models.certification import Certification
from app.models.language import Language
from app.models.skill_evidence import SkillEvidence
from app.models.skill import Skill
from app.models.resume_flag import ResumeFlag, ResumeFlagStatus
from app.schemas.resume import (
    ResumeDetailResponse,
    ResumeUploadResponse,
    ResumeBatchUploadResponse,
    ResumeBatchItemResponse,
)
from app.schemas.resume_flag import ResumeFlagStatusUpdate
from app.services.resume_service import save_resume
from app.services.resume_processing import process_resume
from fastapi import Depends
from app.dependencies.auth import get_current_user

router = APIRouter(
    prefix="/resumes",
    tags=["Resumes"],
    dependencies=[Depends(get_current_user)],
)


# ============================================================
# SINGLE RESUME UPLOAD
# ============================================================

@router.post(
    "/upload",
    response_model=ResumeUploadResponse,
    status_code=201,
)
def upload_resume(
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
):
    try:
        resume = save_resume(
            file=file,
            candidate_id=None,
            db=db,
        )

        process_resume_task.delay(resume.id)

    except ValueError as exc:
        raise HTTPException(
            status_code=400,
            detail=str(exc),
        ) from exc

    return resume


# ============================================================
# MULTIPLE RESUME UPLOAD
# ============================================================
@router.post(
    "/upload-multiple",
    response_model=ResumeBatchUploadResponse,
    status_code=201,
)
def upload_multiple_resumes(
    files: list[UploadFile] = File(...),
    job_id: int | None = Form(None),
    db: Session = Depends(get_db),
):
    if job_id is not None:
        job = db.get(Job, job_id)

        if not job:
            raise HTTPException(
                status_code=404,
                detail="Job not found",
            )

    batch = ResumeBatch(
        job_id=job_id,
        status=ResumeBatchStatus.UPLOADING,
        total_files=len(files),
        successful_uploads=0,
        failed_uploads=0,
    )

    db.add(batch)
    db.commit()
    db.refresh(batch)

    results = []
    successful_resumes = []

    for file in files:
        filename = file.filename or "unknown"

        try:
            resume = save_resume(
                file=file,
                candidate_id=None,
                db=db,
                batch_id=batch.id,
            )

            successful_resumes.append(resume)

            results.append(
                ResumeBatchItemResponse(
                    filename=filename,
                    success=True,
                    resume=ResumeUploadResponse.model_validate(resume),
                    error=None,
                )
            )

        except ValueError as exc:
            results.append(
                ResumeBatchItemResponse(
                    filename=filename,
                    success=False,
                    resume=None,
                    error=str(exc),
                )
            )

        except Exception as exc:
            db.rollback()
            traceback.print_exc()

            results.append(
                ResumeBatchItemResponse(
                    filename=filename,
                    success=False,
                    resume=None,
                    error=f"Resume upload failed: {exc}",
                )
            )

    successful_files = len(successful_resumes)
    failed_files = len(files) - successful_files

    batch.successful_uploads = successful_files
    batch.failed_uploads = failed_files

    if successful_files == 0:
        batch.status = ResumeBatchStatus.FAILED
    else:
        batch.status = ResumeBatchStatus.PROCESSING

    db.commit()
    db.refresh(batch)

    for resume in successful_resumes:
        try:
            process_resume_task.delay(resume.id)

        except Exception as exc:
            traceback.print_exc()

            resume.extraction_status = ExtractionStatus.FAILED

            for result in results:
                if (
                    result.success
                    and result.resume
                    and result.resume.id == resume.id
                ):
                    result.success = False
                    result.error = (
                        f"Resume uploaded but could not be queued "
                        f"for processing: {exc}"
                    )
                    break

            db.commit()

    return ResumeBatchUploadResponse(
        batch_id=batch.id,
        total_files=len(files),
        successful_files=successful_files,
        failed_files=failed_files,
        results=results,
    )

# ============================================================
# GET BATCH STATUS
# ============================================================

@router.get("/batches/{batch_id}")
def get_resume_batch(
    batch_id: int,
    db: Session = Depends(get_db),
):
    batch = (
        db.query(ResumeBatch)
        .filter(ResumeBatch.id == batch_id)
        .first()
    )

    if not batch:
        raise HTTPException(
            status_code=404,
            detail="Resume batch not found.",
        )

    resumes = (
        db.query(Resume)
        .filter(Resume.batch_id == batch_id)
        .all()
    )

    # --------------------------------------------------------
    # Calculate actual processing state from individual resumes
    #
    # This is safer than relying only on batch.status because
    # multiple Celery workers may finish at different times.
    # --------------------------------------------------------

    completed_count = sum(
        1
        for resume in resumes
        if resume.extraction_status == ExtractionStatus.COMPLETED
    )

    failed_processing_count = sum(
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

    # --------------------------------------------------------
    # Determine current batch status
    # --------------------------------------------------------

    if not resumes:
        current_status = ResumeBatchStatus.FAILED

    elif (
        completed_count + failed_processing_count
        == len(resumes)
    ):
        if failed_processing_count == 0:
            current_status = ResumeBatchStatus.COMPLETED

        elif completed_count == 0:
            current_status = ResumeBatchStatus.FAILED

        else:
            current_status = ResumeBatchStatus.PARTIALLY_COMPLETED

    elif processing_count > 0 or uploaded_count > 0:
        current_status = ResumeBatchStatus.PROCESSING

    else:
        current_status = batch.status

    return {
        "batch_id": batch.id,
        "status": current_status,
        "total_files": batch.total_files,

        # Upload statistics
        "successful_uploads": batch.successful_uploads,
        "failed_uploads": batch.failed_uploads,

        # Processing statistics
        "completed": completed_count,
        "processing": processing_count,
        "uploaded": uploaded_count,
        "failed_processing": failed_processing_count,

        "resumes": [
            {
                "id": resume.id,
                "original_filename": resume.original_filename,
                "extraction_status": resume.extraction_status,
                "candidate_id": resume.candidate_id,
            }
            for resume in resumes
        ],
    }


# ============================================================
# MANUAL SINGLE RESUME PROCESSING
# ============================================================

@router.post(
    "/{resume_id}/process",
    response_model=ResumeUploadResponse,
)
def process_resume_endpoint(
    resume_id: int,
    db: Session = Depends(get_db),
):
    resume = db.get(Resume, resume_id)

    if resume is None:
        raise HTTPException(
            status_code=404,
            detail="Resume not found",
        )

    if resume.extraction_status == ExtractionStatus.COMPLETED:
        return resume

    try:
        process_resume(
            resume=resume,
            db=db,
        )

    except ValueError as exc:
        traceback.print_exc()

        raise HTTPException(
            status_code=422,
            detail=str(exc),
        ) from exc

    except Exception as exc:
        traceback.print_exc()

        raise HTTPException(
            status_code=500,
            detail=f"Resume processing failed: {exc}",
        ) from exc

    return resume


# ============================================================
# GET SINGLE RESUME
# ============================================================

@router.get(
    "/{resume_id}",
    response_model=ResumeUploadResponse,
)
def get_resume(
    resume_id: int,
    db: Session = Depends(get_db),
):
    resume = db.get(Resume, resume_id)

    if resume is None:
        raise HTTPException(
            status_code=404,
            detail="Resume not found",
        )

    return resume


# ============================================================
# GET RESUME CONSISTENCY FLAGS
# ============================================================

@router.get("/{resume_id}/flags")
def get_resume_flags(
    resume_id: int,
    db: Session = Depends(get_db),
):
    resume = db.get(Resume, resume_id)

    if resume is None:
        raise HTTPException(
            status_code=404,
            detail="Resume not found",
        )

    flags = (
        db.query(ResumeFlag)
        .filter(ResumeFlag.resume_id == resume_id)
        .order_by(ResumeFlag.created_at.desc())
        .all()
    )

    return {
        "resume_id": resume_id,
        "flags": [
            {
                "id": flag.id,
                "flag_type": flag.flag_type.value,
                "severity": flag.severity.value,
                "title": flag.title,
                "description": flag.description,
                "evidence": flag.evidence,
                "source": flag.source.value,
                "status": flag.status.value,
                "created_at": flag.created_at,
                "updated_at": flag.updated_at,
            }
            for flag in flags
        ],
    }

# ============================================================
# UPDATE RESUME CONSISTENCY FLAG STATUS
# ============================================================

@router.patch("/flags/{flag_id}")
def update_resume_flag_status(
    flag_id: int,
    payload: ResumeFlagStatusUpdate,
    db: Session = Depends(get_db),
):
    flag = db.get(ResumeFlag, flag_id)

    if flag is None:
        raise HTTPException(
            status_code=404,
            detail="Resume flag not found",
        )

    if payload.status not in {
        ResumeFlagStatus.REVIEWED,
        ResumeFlagStatus.DISMISSED,
    }:
        raise HTTPException(
            status_code=400,
            detail="Flag status can only be updated to reviewed or dismissed",
        )

    flag.status = payload.status

    db.commit()
    db.refresh(flag)

    return {
        "id": flag.id,
        "resume_id": flag.resume_id,
        "flag_type": flag.flag_type.value,
        "severity": flag.severity.value,
        "title": flag.title,
        "description": flag.description,
        "evidence": flag.evidence,
        "source": flag.source.value,
        "status": flag.status.value,
        "created_at": flag.created_at,
        "updated_at": flag.updated_at,
    }

# ============================================================
# VIEW / DOWNLOAD RESUME FILE
# ============================================================

@router.get("/{resume_id}/file")
def get_resume_file(
    resume_id: int,
    db: Session = Depends(get_db),
):
    resume = db.get(Resume, resume_id)

    if resume is None:
        raise HTTPException(
            status_code=404,
            detail="Resume not found",
        )

    if not resume.storage_path:
        raise HTTPException(
            status_code=404,
            detail="Resume file is not available",
        )

    file_path = Path(resume.storage_path)

    if not file_path.exists():
        raise HTTPException(
            status_code=404,
            detail="Resume file could not be found in storage",
        )

    media_types = {
        "pdf": "application/pdf",
        "docx": (
            "application/vnd.openxmlformats-officedocument."
            "wordprocessingml.document"
        ),
    }

    media_type = media_types.get(
        resume.file_type.lower()
    )

    if media_type is None:
        raise HTTPException(
            status_code=400,
            detail="Unsupported resume file type",
        )

    return FileResponse(
        path=file_path,
        media_type=media_type,
        filename=resume.original_filename,
        content_disposition_type="inline",
    )

# ============================================================
# GET PROCESSED RESUME PROFILE
# ============================================================

@router.get("/{resume_id}/profile")
def get_resume_profile(
    resume_id: int,
    db: Session = Depends(get_db),
):
    resume = db.get(Resume, resume_id)

    if resume is None:
        raise HTTPException(
            status_code=404,
            detail="Resume not found",
        )

    if resume.candidate_id is None:
        raise HTTPException(
            status_code=409,
            detail="This resume has not been associated with a candidate yet.",
        )

    candidate = db.get(Candidate, resume.candidate_id)

    if candidate is None:
        raise HTTPException(
            status_code=404,
            detail="Candidate associated with this resume was not found",
        )

    if resume.extraction_status != ExtractionStatus.COMPLETED:
        raise HTTPException(
            status_code=409,
            detail="Resume has not been successfully processed yet.",
        )

    skill_evidence = []

    for evidence in candidate.skill_evidence:
        skill = db.get(Skill, evidence.skill_id)

        skill_evidence.append(
            {
                "name": skill.canonical_name if skill else None,
                "category": skill.category if skill else None,
                "aliases_detected": evidence.aliases_detected,
                "years_of_experience": evidence.years_of_experience,
                "last_used": evidence.last_used,
                "proficiency": evidence.proficiency,
                "evidence_count": evidence.evidence_count,
                "explicit": evidence.explicit,
            }
        )

    return {
        "candidate": {
            "id": candidate.id,
            "full_name": candidate.full_name,
            "email": candidate.email,
            "phone": candidate.phone,
            "location": candidate.location,
            "linkedin_url": candidate.linkedin_url,
            "github_url": candidate.github_url,
            "portfolio_url": candidate.portfolio_url,
        },
        "resume": {
            "id": resume.id,
            "source_document_id": str(resume.source_document_id),
            "original_filename": resume.original_filename,
            "file_type": resume.file_type,
            "file_size": resume.file_size,
            "upload_timestamp": resume.upload_timestamp,
            "extraction_timestamp": resume.extraction_timestamp,
            "extraction_status": resume.extraction_status.value,
        },
        "professional_profile": (
            {
                "professional_summary": (
                    candidate.professional_profile.professional_summary
                ),
                "current_job_title": (
                    candidate.professional_profile.current_job_title
                ),
                "seniority_level": str(
                    candidate.professional_profile.seniority_level
                ),
                "total_experience_years": (
                    candidate.professional_profile.total_experience_years
                ),
                "primary_roles": candidate.professional_profile.primary_roles,
                "industries": candidate.professional_profile.industries,
                "domains": candidate.professional_profile.domains,
                "career_focus": candidate.professional_profile.career_focus,
            }
            if candidate.professional_profile
            else None
        ),
        "work_experience": [
            {
                "company": experience.company,
                "job_title": experience.job_title,
                "normalized_job_title": experience.normalized_job_title,
                "location": experience.location,
                "employment_type": experience.employment_type,
                "start_date": experience.start_date,
                "end_date": experience.end_date,
                "date_precision": experience.date_precision,
                "is_current": experience.is_current,
                "description": experience.description,
                "responsibilities": experience.responsibilities,
                "achievements": experience.achievements,
                "skills_used": experience.skills_used,
                "technologies": experience.technologies,
                "domains": experience.domains,
                "seniority_level": experience.seniority_level,
            }
            for experience in candidate.work_experiences
        ],
        "education": [
            {
                "institution": education.institution,
                "degree": education.degree,
                "field_of_study": education.field_of_study,
                "start_date": education.start_date,
                "end_date": education.end_date,
                "grade": education.grade,
            }
            for education in candidate.education
        ],
        "projects": [
            {
                "name": project.name,
                "description": project.description,
                "technologies": project.technologies,
                "skills": project.skills,
                "domain": project.domain,
                "role": project.role,
                "start_date": project.start_date,
                "end_date": project.end_date,
                "outcomes": project.outcomes,
                "url": project.url,
                "project_type": project.project_type,
            }
            for project in candidate.projects
        ],
        "certifications": [
            {
                "name": certification.name,
                "normalized_name": certification.normalized_name,
                "issuing_organization": certification.issuing_organization,
                "issue_date": certification.issue_date,
                "expiration_date": certification.expiration_date,
                "credential_id": certification.credential_id,
                "credential_url": certification.credential_url,
                "status": certification.status,
            }
            for certification in candidate.certifications
        ],
        "languages": [
            {
                "language": language.language,
                "proficiency": language.proficiency,
            }
            for language in candidate.languages
        ],
        "skill_evidence": skill_evidence,
    }