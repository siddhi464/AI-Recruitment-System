from enum import Enum

from pydantic import (
    BaseModel,
    Field,
    model_validator,
)

from app.schemas.matching import CandidateJobMatchResult


# =========================================================
# Screening Source
# =========================================================

class ScreeningSourceType(str, Enum):
    """
    Defines where the Job Description comes from.

    EXISTING_JOB:
        Use a Job already stored in the database.

    TEXT_JD:
        Use an ad-hoc Job Description supplied as text.
    """

    EXISTING_JOB = "existing_job"
    TEXT_JD = "text_jd"
    NATURAL_LANGUAGE_QUERY = "natural_language_query"

# =========================================================
# Candidate Scope
# =========================================================

class CandidateScope(str, Enum):
    """
    Defines which candidates should be screened.

    ALL_CANDIDATES:
        Screen every candidate available in the database.

    JOB_APPLICANTS:
        Screen only candidates who applied to the selected job.
    """

    ALL_CANDIDATES = "all_candidates"
    JOB_APPLICANTS = "job_applicants"


# =========================================================
# Screening Request
# =========================================================

class ScreeningRequest(BaseModel):
    """
    Request used by the AI Screening engine.

    Supported combinations:

    1. Existing Job + All Candidates
    2. Existing Job + Job Applicants
    3. Text JD + All Candidates

    Unsupported:

    Text JD + Job Applicants
    """

    source_type: ScreeningSourceType

    job_id: int | None = None

    jd_text: str | None = Field(
        default=None,
        min_length=20,
    )

    query_text: str | None = Field(
        default=None,
        min_length=3,
        max_length=2000,
    )

    candidate_scope: CandidateScope = (
        CandidateScope.ALL_CANDIDATES
    )

    @model_validator(mode="after")
    def validate_screening_request(self):

        # -------------------------------------------------
        # Existing Job
        # -------------------------------------------------

        if self.source_type == ScreeningSourceType.EXISTING_JOB:

            if self.job_id is None:
                raise ValueError(
                    "job_id is required when "
                    "source_type is existing_job."
                )

            if self.jd_text and self.jd_text.strip():
                raise ValueError(
                    "jd_text must not be provided when "
                    "source_type is existing_job."
                )

            if self.query_text and self.query_text.strip():
                raise ValueError(
                    "query_text must not be provided when "
                    "source_type is existing_job."
                )

        # -------------------------------------------------
        # Text JD
        # -------------------------------------------------

        elif self.source_type == ScreeningSourceType.TEXT_JD:

            if not self.jd_text or not self.jd_text.strip():
                raise ValueError(
                    "jd_text is required when "
                    "source_type is text_jd."
                )

            if self.job_id is not None:
                raise ValueError(
                    "job_id must not be provided when "
                    "source_type is text_jd."
                )

            if self.query_text and self.query_text.strip():
                raise ValueError(
                    "query_text must not be provided when "
                    "source_type is text_jd."
                )

            if (
                self.candidate_scope
                == CandidateScope.JOB_APPLICANTS
            ):
                raise ValueError(
                    "job_applicants scope is only available "
                    "when source_type is existing_job."
                )

        # -------------------------------------------------
        # Natural Language Query
        # -------------------------------------------------

        elif (
            self.source_type
            == ScreeningSourceType.NATURAL_LANGUAGE_QUERY
        ):

            if not self.query_text or not self.query_text.strip():
                raise ValueError(
                    "query_text is required when "
                    "source_type is natural_language_query."
                )

            if self.job_id is not None:
                raise ValueError(
                    "job_id must not be provided when "
                    "source_type is natural_language_query."
                )

            if self.jd_text and self.jd_text.strip():
                raise ValueError(
                    "jd_text must not be provided when "
                    "source_type is natural_language_query."
                )

            if (
                self.candidate_scope
                == CandidateScope.JOB_APPLICANTS
            ):
                raise ValueError(
                    "job_applicants scope is only available "
                    "when source_type is existing_job."
                )

        return self

# =========================================================
# Candidate Screening Result
# =========================================================

class CandidateScreeningResponse(
    CandidateJobMatchResult
):
    """
    Screening result for one candidate.

    CandidateJobMatchResult already contains:

        job_id
        candidate_id
        semantic_similarity
        skills
        experience
        education
        location

    The fields below are screening-specific metadata.
    """

    job_id: int | None = None

    candidate_name: str | None = None

    resume_id: int | None = None

    application_id: int | None = None

    application_status: str | None = None


# =========================================================
# Complete Screening Response
# =========================================================

class ScreeningResponse(BaseModel):
    """
    Complete response returned by the AI Screening engine.
    """

    source_type: ScreeningSourceType

    job_id: int | None = None

    job_title: str | None = None

    candidate_scope: CandidateScope

    total_candidates: int

    matches: list[ CandidateScreeningResponse ] = Field(default_factory=list)