from datetime import datetime
from enum import Enum
from uuid import UUID

from pydantic import BaseModel, Field, model_validator


# ---------------------------------------------------------
# Enums
# ---------------------------------------------------------

class EmploymentType(str, Enum):
    FULL_TIME = "full_time"
    PART_TIME = "part_time"
    CONTRACT = "contract"
    INTERNSHIP = "internship"
    TEMPORARY = "temporary"
    FREELANCE = "freelance"
    VOLUNTEER = "volunteer"
    UNKNOWN = "unknown"


class JobStatus(str, Enum):
    DRAFT = "draft"
    ACTIVE = "active"
    CLOSED = "closed"
    ARCHIVED = "archived"


class JobRequirementType(str, Enum):
    RESPONSIBILITY = "responsibility"
    QUALIFICATION = "qualification"
    BENEFIT = "benefit"


class JobSkillRequirementType(str, Enum):
    REQUIRED = "required"
    PREFERRED = "preferred"


class JobSkillImportance(str, Enum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"


# ---------------------------------------------------------
# Experience
# ---------------------------------------------------------

class ExperienceRange(BaseModel):
    minimum_years: float | None = Field(
        default=None,
        ge=0,
    )

    maximum_years: float | None = Field(
        default=None,
        ge=0,
    )

    @model_validator(mode="after")
    def validate_range(self):
        if (
            self.minimum_years is not None
            and self.maximum_years is not None
            and self.maximum_years < self.minimum_years
        ):
            raise ValueError(
                "maximum_years cannot be less than minimum_years"
            )

        return self


# ---------------------------------------------------------
# Salary
# ---------------------------------------------------------

class SalaryRange(BaseModel):
    minimum: float | None = Field(
        default=None,
        ge=0,
    )

    maximum: float | None = Field(
        default=None,
        ge=0,
    )

    currency: str | None = Field(
        default=None,
        max_length=10,
    )

    @model_validator(mode="after")
    def validate_range(self):
        if (
            self.minimum is not None
            and self.maximum is not None
            and self.maximum < self.minimum
        ):
            raise ValueError(
                "maximum cannot be less than minimum"
            )

        return self


# ---------------------------------------------------------
# Skills
# ---------------------------------------------------------

class JobSkill(BaseModel):
    name: str = Field(
        min_length=1,
        max_length=100,
    )

    normalized_name: str = Field(
        min_length=1,
        max_length=100,
    )

    requirement_type: JobSkillRequirementType = (
        JobSkillRequirementType.REQUIRED
    )

    importance: JobSkillImportance | None = None


# ---------------------------------------------------------
# Education
# ---------------------------------------------------------

class JobEducation(BaseModel):
    degree: str | None = Field(
        default=None,
        max_length=150,
    )

    field_of_study: str | None = Field(
        default=None,
        max_length=150,
    )

    minimum_level: str | None = Field(
        default=None,
        max_length=100,
    )

    required: bool = True


# ---------------------------------------------------------
# Requirements
# ---------------------------------------------------------

class JobRequirement(BaseModel):
    content: str = Field(
        min_length=1,
        max_length=2000,
    )

    required: bool = True


# ---------------------------------------------------------
# Job Creation
# ---------------------------------------------------------

class JobCreate(BaseModel):
    title: str = Field(
        min_length=1,
        max_length=255,
    )

    status: JobStatus = JobStatus.ACTIVE

    department: str | None = Field(
        default=None,
        max_length=150,
    )

    location: str | None = Field(
        default=None,
        max_length=150,
    )

    employment_type: EmploymentType | None = None

    experience: ExperienceRange = Field(
        default_factory=ExperienceRange
    )

    salary: SalaryRange = Field(
        default_factory=SalaryRange
    )

    work_authorization: str | None = Field(
        default=None,
        max_length=255,
    )

    number_of_openings: int | None = Field(
        default=None,
        ge=1,
    )

    description: str | None = None

    skills: list[JobSkill] = Field(
        default_factory=list
    )

    education: list[JobEducation] = Field(
        default_factory=list
    )

    responsibilities: list[JobRequirement] = Field(
        default_factory=list
    )

    qualifications: list[JobRequirement] = Field(
        default_factory=list
    )

    benefits: list[JobRequirement] = Field(
        default_factory=list
    )

# ---------------------------------------------------------
# Job Update
# ---------------------------------------------------------

class JobUpdate(JobCreate):
    """
    Editable job fields.

    The job lifecycle status is intentionally not included here.
    Status changes are handled through a separate workflow.
    """

    pass
# ---------------------------------------------------------
# Job Response
# ---------------------------------------------------------

class JobResponse(BaseModel):
    id: int

    source_document_id: UUID | None = None

    title: str

    department: str | None = None

    location: str | None = None

    employment_type: EmploymentType | None = None

    experience: ExperienceRange

    salary: SalaryRange

    work_authorization: str | None = None

    number_of_openings: int | None = None

    description: str | None = None

    status: JobStatus

    created_at: datetime

    updated_at: datetime

    model_config = {
        "from_attributes": True,
    }


class JobDocumentUploadResponse(BaseModel):
    document_id: UUID

    original_filename: str

    file_type: str

    file_size: int

    extracted_text_length: int

class JobExtractionResponse(BaseModel):
    document_id: UUID

    original_filename: str

    extracted_text_length: int

    job: JobCreate

class JobConfirm(BaseModel):
    document_id: UUID

    job: JobCreate

class JobListItem(BaseModel):
    id: int

    title: str

    department: str | None = None

    location: str | None = None

    employment_type: EmploymentType | None = None

    experience: ExperienceRange

    status: JobStatus

    created_at: datetime

    model_config = {
        "from_attributes": True,
    }

class JobDetailResponse(JobResponse):
    skills: list[JobSkill] = Field(
        default_factory=list
    )

    education: list[JobEducation] = Field(
        default_factory=list
    )

    responsibilities: list[JobRequirement] = Field(
        default_factory=list
    )

    qualifications: list[JobRequirement] = Field(
        default_factory=list
    )

    benefits: list[JobRequirement] = Field(
        default_factory=list
    )

