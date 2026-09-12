from datetime import datetime
from enum import Enum
from uuid import UUID
from pydantic import BaseModel, Field, HttpUrl, field_validator





class SkillEvidence(BaseModel):
    name: str = Field(min_length=1, max_length=100)
    normalized_name: str = Field(min_length=1, max_length=100)
    category: str = Field(min_length=1, max_length=50)
    aliases_detected: list[str] = Field(default_factory=list)
    years_of_experience: float | None = Field(default=None, ge=0)
    last_used: str | None = None
    proficiency: str | None = None
    evidence_count: int = Field(default=0, ge=0)
    explicit: bool = True


class SeniorityLevel(str, Enum):
    INTERN = "intern"
    JUNIOR = "junior"
    MID = "mid"
    SENIOR = "senior"
    LEAD = "lead"
    MANAGER = "manager"
    DIRECTOR = "director"
    EXECUTIVE = "executive"
    UNKNOWN = "unknown"


class ProfessionalProfile(BaseModel):
    professional_summary: str | None = None
    current_job_title: str | None = Field(default=None, max_length=150)
    seniority_level: SeniorityLevel = SeniorityLevel.UNKNOWN
    total_experience_years: float | None = Field(default=None, ge=0)
    primary_roles: list[str] = Field(default_factory=list)
    industries: list[str] = Field(default_factory=list)
    domains: list[str] = Field(default_factory=list)
    career_focus: list[str] = Field(default_factory=list)


class EmploymentType(str, Enum):
    FULL_TIME = "full_time"
    PART_TIME = "part_time"
    CONTRACT = "contract"
    FREELANCE = "freelance"
    INTERNSHIP = "internship"
    TEMPORARY = "temporary"
    VOLUNTEER = "volunteer"
    UNKNOWN = "unknown"


class DatePrecision(str, Enum):
    YEAR = "year"
    MONTH = "month"
    UNKNOWN = "unknown"


class WorkExperience(BaseModel):
    company: str = Field(min_length=1, max_length=255)
    job_title: str = Field(min_length=1, max_length=150)
    normalized_job_title: str | None = Field(default=None, max_length=150)
    location: str | None = Field(default=None, max_length=150)
    employment_type: EmploymentType = EmploymentType.UNKNOWN
    start_date: str | None = None
    end_date: str | None = None
    date_precision: DatePrecision = DatePrecision.UNKNOWN
    is_current: bool = False
    description: str | None = None
    responsibilities: list[str] = Field(default_factory=list)
    achievements: list[str] = Field(default_factory=list)
    skills_used: list[str] = Field(default_factory=list)
    technologies: list[str] = Field(default_factory=list)
    domains: list[str] = Field(default_factory=list)
    seniority_level: SeniorityLevel = SeniorityLevel.UNKNOWN


class Education(BaseModel):
    institution: str = Field(min_length=1, max_length=255)
    degree: str | None = Field(default=None, max_length=150)
    field_of_study: str | None = Field(default=None, max_length=150)
    start_date: str | None = None
    end_date: str | None = None
    grade: str | None = Field(default=None, max_length=100)


class ProjectType(str, Enum):
    PROFESSIONAL = "professional"
    PERSONAL = "personal"
    ACADEMIC = "academic"
    OPEN_SOURCE = "open_source"
    FREELANCE = "freelance"
    RESEARCH = "research"
    UNKNOWN = "unknown"


class Project(BaseModel):
    name: str = Field(min_length=1, max_length=255)
    description: str | None = None
    technologies: list[str] = Field(default_factory=list)
    skills: list[str] = Field(default_factory=list)
    domain: str | None = Field(default=None, max_length=100)
    role: str | None = Field(default=None, max_length=150)
    start_date: str | None = None
    end_date: str | None = None
    outcomes: list[str] = Field(default_factory=list)
    url: HttpUrl | None = None
    project_type: ProjectType = ProjectType.UNKNOWN


class CertificationStatus(str, Enum):
    ACTIVE = "active"
    EXPIRED = "expired"
    UNKNOWN = "unknown"


class Certification(BaseModel):
    name: str = Field(min_length=1, max_length=255)
    normalized_name: str | None = Field(default=None, max_length=255)
    issuing_organization: str | None = Field(default=None, max_length=255)
    issue_date: str | None = None
    expiration_date: str | None = None
    credential_id: str | None = Field(default=None, max_length=150)
    credential_url: HttpUrl | None = None
    status: CertificationStatus = CertificationStatus.UNKNOWN


class Language(BaseModel):
    language: str = Field(min_length=1, max_length=100)
    proficiency: str | None = Field(default=None, max_length=100)


class ResumeMetadata(BaseModel):
    source_document_id: UUID
    original_filename: str = Field(min_length=1, max_length=255)
    file_type: str = Field(min_length=1, max_length=50)
    file_size: int = Field(ge=0)
    upload_timestamp: datetime
    extraction_timestamp: datetime | None = None


class IdentityContact(BaseModel):
    full_name: str = Field(min_length=1, max_length=255)
    email: str | None = None
    phone: str | None = Field(default=None, max_length=50)
    linkedin_url: HttpUrl | None = None
    github_url: HttpUrl | None = None
    portfolio_url: HttpUrl | None = None

    @field_validator(
        "linkedin_url",
        "github_url",
        "portfolio_url",
        mode="before",
    )
    @classmethod
    def normalize_url(cls, value):
        if value is None:
            return None

        if not isinstance(value, str):
            return value

        value = value.strip()

        if not value:
            return None

        if not value.startswith(("http://", "https://")):
            value = "https://" + value

        return value


class Skills(BaseModel):
    technical_skills: list[str] = Field(default_factory=list)
    tools_and_technologies: list[str] = Field(default_factory=list)
    soft_skills: list[str] = Field(default_factory=list)
    domain_skills: list[str] = Field(default_factory=list)
    skill_evidence: list[SkillEvidence] = Field(default_factory=list)


class ResumeProfile(BaseModel):
    identity: IdentityContact
    professional_profile: ProfessionalProfile
    skills: Skills
    work_experience: list[WorkExperience] = Field(default_factory=list)
    education: list[Education] = Field(default_factory=list)
    projects: list[Project] = Field(default_factory=list)
    certifications: list[Certification] = Field(default_factory=list)
    languages: list[Language] = Field(default_factory=list)
    resume_metadata: ResumeMetadata

class ResumeUploadResponse(BaseModel):
    id: int
    candidate_id: int | None = None
    original_filename: str
    file_type: str
    file_size: int
    extraction_status: str

    model_config = {
        "from_attributes": True,
    }

class ResumeBatchItemResponse(BaseModel):
    filename: str
    success: bool
    resume: ResumeUploadResponse | None = None
    error: str | None = None


class ResumeBatchUploadResponse(BaseModel):
    batch_id: int
    total_files: int
    successful_files: int
    failed_files: int
    results: list[ResumeBatchItemResponse]
    
class ResumeCandidateResponse(BaseModel):
    id: int
    full_name: str
    email: str | None = None
    phone: str | None = None
    location: str | None = None
    linkedin_url: str | None = None
    github_url: str | None = None
    portfolio_url: str | None = None

    model_config = {
        "from_attributes": True,
    }


class ResumeDetailResponse(BaseModel):
    id: int
    source_document_id: UUID
    candidate_id: int
    original_filename: str
    file_type: str
    file_size: int
    upload_timestamp: datetime
    extraction_timestamp: datetime | None = None
    extraction_status: str

    candidate: ResumeCandidateResponse
    professional_profile: ProfessionalProfile | None = None
    skills: Skills
    work_experience: list[WorkExperience] = Field(default_factory=list)
    education: list[Education] = Field(default_factory=list)
    projects: list[Project] = Field(default_factory=list)
    certifications: list[Certification] = Field(default_factory=list)
    languages: list[Language] = Field(default_factory=list)

    model_config = {
        "from_attributes": True,
    }