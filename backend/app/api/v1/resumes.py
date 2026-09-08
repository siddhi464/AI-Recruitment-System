#Resume ROuter
import traceback

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile

from sqlalchemy.orm import Session

from app.database import get_db
from app.models.candidate import Candidate
from app.schemas.resume import (
    ResumeDetailResponse,
    ResumeUploadResponse,
    ResumeBatchUploadResponse,
    ResumeBatchItemResponse,
)
from app.services.resume_service import save_resume
from app.services.resume_processing import process_resume
from app.models.resume import ExtractionStatus, Resume

from app.models.professional_profile import ProfessionalProfile
from app.models.work_experience import WorkExperience
from app.models.education import Education
from app.models.project import Project
from app.models.certification import Certification
from app.models.language import Language
from app.models.skill_evidence import SkillEvidence
from app.models.skill import Skill


router = APIRouter(prefix="/resumes", tags=["Resumes"])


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

    except ValueError as exc:
        # resume.extraction_status = ExtractionStatus.FAILED

        raise HTTPException(
            status_code=400,
            detail=str(exc),
        ) from exc

    return resume

@router.post(
    "/upload-multiple",
    response_model=ResumeBatchUploadResponse,
    status_code=201,
)
def upload_multiple_resumes(
    files: list[UploadFile] = File(...),
    db: Session = Depends(get_db),
):
    results = []

    for file in files:
        filename = file.filename or "unknown"

        try:
            resume = save_resume(
                file=file,
                candidate_id=None,
                db=db,
            )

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
            traceback.print_exc()

            results.append(
                ResumeBatchItemResponse(
                    filename=filename,
                    success=False,
                    resume=None,
                    error=f"Resume upload failed: {exc}",
                )
            )

    successful_files = sum(
        1 for result in results if result.success
    )

    failed_files = len(results) - successful_files

    return ResumeBatchUploadResponse(
        total_files=len(files),
        successful_files=successful_files,
        failed_files=failed_files,
        results=results,
    )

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
                "professional_summary": candidate.professional_profile.professional_summary,
                "current_job_title": candidate.professional_profile.current_job_title,
                "seniority_level": str(
                    candidate.professional_profile.seniority_level
                ),
                "total_experience_years": candidate.professional_profile.total_experience_years,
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