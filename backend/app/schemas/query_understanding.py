from enum import Enum

from pydantic import BaseModel, Field, model_validator

# =========================================================
# Query Intent
# =========================================================


class QueryIntent(str, Enum):
    """
    Defines the type of candidate search requested
    by the recruiter.
    """

    SKILL_SEARCH = "skill_search"

    EXPERIENCE_SEARCH = "experience_search"

    ROLE_SEARCH = "role_search"

    HYBRID_SEARCH = "hybrid_search"

    SEMANTIC_SEARCH = "semantic_search"


# =========================================================
# Skill Criterion
# =========================================================


class QuerySkill(BaseModel):
    """
    Represents a skill mentioned in a recruiter query.
    """

    name: str = Field(
        min_length=1,
        max_length=150,
    )

    required: bool = True


# =========================================================
# Structured Natural-Language Query
# =========================================================


class CandidateQuery(BaseModel):
    """
    Structured representation of a recruiter's
    natural-language candidate search.

    Gemini will convert the natural-language query
    into this structure.

    The backend will then use these criteria to
    evaluate actual candidate data.
    """

    intent: QueryIntent

    skills: list[QuerySkill] = Field(
        default_factory=list,
    )

    minimum_experience_years: float | None = Field(
        default=None,
        ge=0,
    )

    maximum_experience_years: float | None = Field(
        default=None,
        ge=0,
    )

    role: str | None = Field(
        default=None,
        max_length=150,
    )

    location: str | None = Field(
        default=None,
        max_length=150,
    )

    education: str | None = Field(
        default=None,
        max_length=200,
    )

    semantic_query: str | None = Field(
        default=None,
        max_length=1000,
    )

    @model_validator(mode="after")
    def validate_experience_range(self):
        if (
            self.minimum_experience_years is not None
            and self.maximum_experience_years is not None
            and self.minimum_experience_years
            > self.maximum_experience_years
        ):
            raise ValueError(
                "minimum_experience_years cannot be "
                "greater than maximum_experience_years."
            )

        return self