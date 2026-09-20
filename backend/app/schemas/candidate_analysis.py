from pydantic import BaseModel, Field


# =========================================================
# Request
# =========================================================

class CandidateAnalysisRequest(BaseModel):
    """
    Context used to generate AI analysis for a candidate.

    The candidate itself is identified by the URL path.
    The screening context is supplied by the caller.
    """

    resume_id: int | None = Field(
        default=None,
        description=(
            "Specific resume to analyze. "
            "Recommended when the candidate has multiple resumes."
        ),
    )

    job_id: int | None = Field(
        default=None,
        description=(
            "Existing job against which the candidate should "
            "be analyzed."
        ),
    )

    screening_context: dict | None = Field(
        default=None,
        description=(
            "Ad-hoc screening/JD context when an existing job "
            "is not being used."
        ),
    )


# =========================================================
# AI Analysis Response
# =========================================================

class CandidateAnalysisSummary(BaseModel):
    summary: str = Field(
        description=(
            "A concise factual summary of the candidate "
            "based only on the resume."
        )
    )


class CandidateAnalysisMatch(BaseModel):
    strengths: list[str] = Field(
        default_factory=list,
        description=(
            "Relevant strengths supported by the candidate "
            "resume and screening context."
        ),
    )

    skill_gaps: list[str] = Field(
        default_factory=list,
        description=(
            "Skills or qualifications from the screening "
            "context that are not sufficiently evidenced "
            "in the resume."
        ),
    )

    experience_analysis: str | None = Field(
        default=None,
        description=(
            "Factual explanation of the candidate's relevant "
            "experience."
        ),
    )


class CandidateAnalysis(BaseModel):
    summary: CandidateAnalysisSummary

    match_analysis: CandidateAnalysisMatch

    why_candidate: list[str] = Field(
        default_factory=list,
        description=(
            "Evidence-based reasons the candidate matched "
            "the screening context."
        ),
    )

    interview_questions: list[str] = Field(
        default_factory=list,
        description=(
            "Role-specific interview questions based on the "
            "candidate resume and screening context."
        ),
    )


# =========================================================
# API Response
# =========================================================

class CandidateAnalysisResponse(BaseModel):
    candidate_id: int
    candidate_name: str

    resume_id: int | None = None
    job_id: int | None = None

    analysis: CandidateAnalysis