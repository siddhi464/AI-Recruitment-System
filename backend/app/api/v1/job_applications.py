from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.job import Job
from app.models.candidate import Candidate
from app.models.resume import Resume
from app.models.job_application import (
    JobApplication,
    JobApplicationStatus,
)
from app.schemas.job_application import (
    JobApplicationCreate,
    JobApplicationResponse,
    JobApplicationStatusUpdate,
)
from fastapi import Depends
from app.dependencies.auth import get_current_user

router = APIRouter(
    prefix="/jobs",
    tags=["Job Applications"],
    dependencies=[Depends(get_current_user)],
)


# =========================================================
# Create Application
# =========================================================

@router.post(
    "/{job_id}/applications",
    response_model=JobApplicationResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_application(
    job_id: int,
    payload: JobApplicationCreate,
    db: Session = Depends(get_db),
):
    # -----------------------------------------------------
    # Check Job
    # -----------------------------------------------------

    job = db.get(Job, job_id)

    if not job:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Job not found",
        )

    # -----------------------------------------------------
    # Check Candidate
    # -----------------------------------------------------

    candidate = db.get(
        Candidate,
        payload.candidate_id,
    )

    if not candidate:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Candidate not found",
        )

    # -----------------------------------------------------
    # Check Resume
    # -----------------------------------------------------

    resume = db.get(
        Resume,
        payload.resume_id,
    )

    if not resume:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Resume not found",
        )

    # -----------------------------------------------------
    # Ensure Resume belongs to Candidate
    # -----------------------------------------------------

    if resume.candidate_id != candidate.id:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Resume does not belong to the specified candidate",
        )

    # -----------------------------------------------------
    # Prevent Duplicate Application
    # -----------------------------------------------------

    existing_application = db.scalar(
        select(JobApplication).where(
            JobApplication.job_id == job_id,
            JobApplication.candidate_id == candidate.id,
        )
    )

    if existing_application:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Candidate has already applied to this job",
        )

    # -----------------------------------------------------
    # Create Application
    # -----------------------------------------------------

    application = JobApplication(
        job_id=job.id,
        candidate_id=candidate.id,
        resume_id=resume.id,
        status=JobApplicationStatus.APPLIED,
    )

    db.add(application)
    db.commit()
    db.refresh(application)

    return application


# =========================================================
# Get Applications for a Job
# =========================================================

@router.get(
    "/{job_id}/applications",
    response_model=list[JobApplicationResponse],
)
def get_job_applications(
    job_id: int,
    db: Session = Depends(get_db),
):
    job = db.get(Job, job_id)

    if not job:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Job not found",
        )

    applications = db.scalars(
        select(JobApplication)
        .where(JobApplication.job_id == job_id)
        .order_by(JobApplication.applied_at.desc())
    ).all()

    return applications


# =========================================================
# Get Applications for a Candidate
# =========================================================

@router.get(
    "/candidates/{candidate_id}",
    response_model=list[JobApplicationResponse],
)
def get_candidate_applications(
    candidate_id: int,
    db: Session = Depends(get_db),
):
    candidate = db.get(
        Candidate,
        candidate_id,
    )

    if not candidate:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Candidate not found",
        )

    applications = db.scalars(
        select(JobApplication)
        .where(
            JobApplication.candidate_id == candidate_id
        )
        .order_by(JobApplication.applied_at.desc())
    ).all()

    return applications


# =========================================================
# Update Application Status
# =========================================================

@router.patch(
    "/{application_id}/status",
    response_model=JobApplicationResponse,
)
def update_application_status(
    application_id: int,
    payload: JobApplicationStatusUpdate,
    db: Session = Depends(get_db),
):
    application = db.get(
        JobApplication,
        application_id,
    )

    if not application:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Application not found",
        )

    application.status = payload.status

    db.commit()
    db.refresh(application)

    return application