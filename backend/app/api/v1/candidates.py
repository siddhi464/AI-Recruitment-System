from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.candidate import Candidate
from app.models.resume import ExtractionStatus, Resume
from app.models.skill import Skill
from app.schemas.candidate import CandidateCreate, CandidateResponse
from app.schemas.candidate_analysis import (
    CandidateAnalysisRequest,
    CandidateAnalysisResponse,
)
from app.services.candidate_analysis_service import CandidateAnalysisService
from fastapi import Depends
from app.dependencies.auth import get_current_user

router = APIRouter(
    prefix="/candidates",
    tags=["Candidates"],
    dependencies=[Depends(get_current_user)],
)


# ============================================================
# CREATE CANDIDATE
# ============================================================

@router.post(
    "",
    response_model=CandidateResponse,
    status_code=201,
)
def create_candidate(
    candidate_data: CandidateCreate,
    db: Session = Depends(get_db),
):
    candidate = Candidate(
        full_name=candidate_data.full_name,
    )

    db.add(candidate)
    db.commit()
    db.refresh(candidate)

    return candidate


# ============================================================
# GET CANDIDATE
# ============================================================

@router.get(
    "/{candidate_id}",
    response_model=CandidateResponse,
)
def get_candidate(
    candidate_id: int,
    db: Session = Depends(get_db),
):
    candidate = db.get(Candidate, candidate_id)

    if candidate is None:
        raise HTTPException(
            status_code=404,
            detail="Candidate not found",
        )

    return candidate


# ============================================================
# GET CANDIDATE PROFILE
# ============================================================

@router.get("/{candidate_id}/profile")
def get_candidate_profile(
    candidate_id: int,
    db: Session = Depends(get_db),
):
    """
    Return the candidate's complete profile.

    This endpoint is candidate-centric rather than resume-centric.
    It is useful when a screening result contains candidate_id
    but does not contain a specific resume_id.
    """

    # ---------------------------------------------------------
    # 1. Find candidate
    # ---------------------------------------------------------

    candidate = db.get(Candidate, candidate_id)

    if candidate is None:
        raise HTTPException(
            status_code=404,
            detail="Candidate not found",
        )

    # ---------------------------------------------------------
    # 2. Find latest completed resume
    # ---------------------------------------------------------

    resume = (
        db.query(Resume)
        .filter(
            Resume.candidate_id == candidate.id,
            Resume.extraction_status == ExtractionStatus.COMPLETED,
        )
        .order_by(Resume.upload_timestamp.desc())
        .first()
    )

    # ---------------------------------------------------------
    # 3. Build skill evidence
    # ---------------------------------------------------------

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

    # ---------------------------------------------------------
    # 4. Resume metadata
    # ---------------------------------------------------------

    resume_data = None

    if resume is not None:
        resume_data = {
            "id": resume.id,
            "source_document_id": str(resume.source_document_id),
            "original_filename": resume.original_filename,
            "file_type": resume.file_type,
            "file_size": resume.file_size,
            "upload_timestamp": resume.upload_timestamp,
            "extraction_timestamp": resume.extraction_timestamp,
            "extraction_status": resume.extraction_status.value,
        }

    # ---------------------------------------------------------
    # 5. Return complete candidate profile
    # ---------------------------------------------------------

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

        "resume": resume_data,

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


# ============================================================
# AI CANDIDATE ANALYSIS
# ============================================================

@router.post(
    "/{candidate_id}/analysis",
    response_model=CandidateAnalysisResponse,
)
def analyze_candidate(
    candidate_id: int,
    request: CandidateAnalysisRequest,
    db: Session = Depends(get_db),
):
    """
    Generate an AI-assisted factual analysis of a candidate.

    The analysis can be performed against:

    1. An existing stored job using job_id.
    2. An ad-hoc recruiter screening context using screening_context.

    The supplied resume_id identifies the exact resume that should
    be analyzed. If omitted, the service uses the candidate's
    latest completed resume.

    The output is advisory and does not make a hiring decision.
    """

    # ---------------------------------------------------------
    # 1. Candidate validation
    # ---------------------------------------------------------

    candidate = db.get(Candidate, candidate_id)

    if candidate is None:
        raise HTTPException(
            status_code=404,
            detail="Candidate not found",
        )

    # ---------------------------------------------------------
    # 2. Build candidate data
    # ---------------------------------------------------------

    try:
        candidate_data, resume = (
            CandidateAnalysisService.build_candidate_data(
                db=db,
                candidate_id=candidate_id,
                resume_id=request.resume_id,
            )
        )

    except ValueError as exc:
        raise HTTPException(
            status_code=404,
            detail=str(exc),
        ) from exc

    # ---------------------------------------------------------
    # 3. Validate screening context
    # ---------------------------------------------------------

    if request.job_id is not None and request.screening_context is not None:
        raise HTTPException(
            status_code=400,
            detail=(
                "Provide either job_id or screening_context, "
                "not both."
            ),
        )

    if request.job_id is None and request.screening_context is None:
        raise HTTPException(
            status_code=400,
            detail=(
                "Either job_id or screening_context must be provided."
            ),
        )

    # ---------------------------------------------------------
    # 4. Build context from existing job
    # ---------------------------------------------------------

    if request.job_id is not None:
        try:
            screening_context = (
                CandidateAnalysisService.build_job_screening_context(
                    db=db,
                    job_id=request.job_id,
                )
            )

        except ValueError as exc:
            raise HTTPException(
                status_code=404,
                detail=str(exc),
            ) from exc

    # ---------------------------------------------------------
    # 5. Use ad-hoc screening context
    # ---------------------------------------------------------

    else:
        screening_context = request.screening_context

        if not screening_context:
            raise HTTPException(
                status_code=400,
                detail="Screening context cannot be empty.",
            )

    # ---------------------------------------------------------
    # 6. Generate AI analysis
    # ---------------------------------------------------------

    try:
        analysis = CandidateAnalysisService.generate_analysis(
            candidate_data=candidate_data,
            screening_context=screening_context,
        )

    except ValueError as exc:
        raise HTTPException(
            status_code=422,
            detail=str(exc),
        ) from exc

    except Exception as exc:
        raise HTTPException(
            status_code=500,
            detail="Failed to generate candidate analysis.",
        ) from exc

    # ---------------------------------------------------------
    # 7. Return analysis
    # ---------------------------------------------------------

    return CandidateAnalysisResponse(
        candidate_id=candidate.id,
        candidate_name=candidate.full_name,
        resume_id=resume.id,
        job_id=request.job_id,
        analysis=analysis,
    )