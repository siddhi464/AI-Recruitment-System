from pydantic import BaseModel, Field


# =========================================================
# Skill Matching
# =========================================================

class SkillMatch(BaseModel):
    name: str

    matched: bool
    match_type: str | None = None

    candidate_skill: str | None = None

    years_of_experience: float | None = None
    proficiency: str | None = None
    evidence_count: int | None = None


class SkillMatchingResult(BaseModel):
    required: list[SkillMatch] = Field(
        default_factory=list
    )

    preferred: list[SkillMatch] = Field(
        default_factory=list
    )

    matched_count: int = 0

    missing_required_count: int = 0
    missing_preferred_count: int = 0


# =========================================================
# Experience Matching
# =========================================================

class ExperienceMatchingResult(BaseModel):
    required_minimum_years: float | None = None
    required_maximum_years: float | None = None
    candidate_years: float | None = None
    status: str = "UNKNOWN"
    meets_minimum: bool | None = None
    within_required_range: bool | None = None


# =========================================================
# Education Matching
# =========================================================

class EducationMatch(BaseModel):
    requirement: str | None = None
    status: str = "UNKNOWN"
    match_type: str | None = None
    candidate_degree: str | None = None
    candidate_field_of_study: str | None = None


class EducationMatchingResult(BaseModel):
    requirements: list[EducationMatch] = Field(default_factory=list)
    matched_count: int = 0
    missing_required_count: int = 0
    unknown_required_count: int = 0

# =========================================================
# Location Matching
# =========================================================

class LocationMatchingResult(BaseModel):
    job_location: str | None = None
    candidate_location: str | None = None
    status: str = "UNKNOWN"
    match_type: str | None = None


# =========================================================
# Complete Matching Result
# =========================================================

class CandidateJobMatchResult(BaseModel):
    job_id: int | None = None
    candidate_id: int

    semantic_similarity: float | None = None

    skills: SkillMatchingResult = Field(
        default_factory=SkillMatchingResult
    )

    experience: ExperienceMatchingResult = Field(
        default_factory=ExperienceMatchingResult
    )

    education: EducationMatchingResult = Field(
        default_factory=EducationMatchingResult
    )

    location: LocationMatchingResult = Field(
        default_factory=LocationMatchingResult
    )


# =========================================================
# API Response Schemas
# =========================================================

class CandidateMatchResponse(CandidateJobMatchResult):
    """
    Matching result for a candidate who applied to a job.
    Includes application-level information needed by the recruiter.
    """

    application_id: int
    resume_id: int
    candidate_name: str | None = None
    application_status: str


class JobMatchesResponse(BaseModel):
    """
    Matching results for all candidates who applied to a job.
    """

    job_id: int
    job_title: str
    total_applicants: int
    matches: list[CandidateMatchResponse] = Field(
        default_factory=list
    )