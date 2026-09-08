from datetime import datetime
from enum import Enum

from pydantic import BaseModel, ConfigDict


class JobApplicationStatus(str, Enum):
    APPLIED = "applied"
    SCREENING = "screening"
    SHORTLISTED = "shortlisted"
    INTERVIEW = "interview"
    REJECTED = "rejected"
    HIRED = "hired"
    WITHDRAWN = "withdrawn"


class JobApplicationCreate(BaseModel):
    candidate_id: int
    resume_id: int


class JobApplicationStatusUpdate(BaseModel):
    status: JobApplicationStatus


class JobApplicationResponse(BaseModel):
    id: int

    job_id: int
    candidate_id: int
    resume_id: int

    status: JobApplicationStatus

    applied_at: datetime
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(
        from_attributes=True,
    )