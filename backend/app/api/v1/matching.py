from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.job import Job
from app.models.candidate import Candidate
from app.models.job_application import JobApplication

from app.schemas.matching import (
    CandidateMatchResponse,
    JobMatchesResponse,
)

from app.services.matching_service import MatchingService
from fastapi import Depends
from app.dependencies.auth import get_current_user

router = APIRouter(
    prefix="/jobs",
    tags=["Matching"],
    dependencies=[Depends(get_current_user)],
)


# =========================================================
# Get Candidate Matches for a Job
# =========================================================

@router.get(
    "/{job_id}/matches",
    response_model=JobMatchesResponse,
)
def get_job_matches(
    job_id: int,
    db: Session = Depends(get_db),
):
    """
    Generate matching analysis for every candidate
    who has applied to the specified job.

    This endpoint does NOT rank, reject, shortlist,
    or make hiring decisions.
    """

    # -----------------------------------------------------
    # Verify job exists
    # -----------------------------------------------------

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

    # -----------------------------------------------------
    # Get all applications for this job
    # -----------------------------------------------------

    applications = (
        db.query(JobApplication)
        .filter(
            JobApplication.job_id == job_id
        )
        .order_by(
            JobApplication.applied_at.asc()
        )
        .all()
    )

    matches = []

    # -----------------------------------------------------
    # Match every applicant
    # -----------------------------------------------------

    for application in applications:

        candidate = (
            db.query(Candidate)
            .filter(
                Candidate.id == application.candidate_id
            )
            .first()
        )

        # Candidate should normally always exist because
        # of the foreign-key relationship. However, don't
        # let one bad record break the entire response.
        if candidate is None:
            continue

        match_result = (
            MatchingService.match_candidate_to_job(
                db=db,
                job=job,
                candidate=candidate,
            )
        )

        # SQLAlchemy may return either the enum or its
        # underlying string value depending on configuration.
        application_status = application.status

        if hasattr(application_status, "value"):
            application_status = (
                application_status.value
            )

        matches.append(
            CandidateMatchResponse(
                application_id=application.id,
                resume_id=application.resume_id,
                candidate_name=candidate.full_name,
                application_status=str(
                    application_status
                ),
                job_id=match_result.job_id,
                candidate_id=match_result.candidate_id,
                semantic_similarity=(
                    match_result.semantic_similarity
                ),
                skills=match_result.skills,
                experience=match_result.experience,
                education=match_result.education,
                location=match_result.location,
            )
        )

    # -----------------------------------------------------
    # Return complete job matching response
    # -----------------------------------------------------

    return JobMatchesResponse(
        job_id=job.id,
        job_title=job.title,
        total_applicants=len(applications),
        matches=matches,
    )