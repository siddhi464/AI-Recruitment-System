from sqlalchemy import String
from sqlalchemy.orm import Mapped, mapped_column, relationship
from datetime import datetime

from sqlalchemy import DateTime, String
from app.models.base import Base
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from app.models.resume import Resume
    from app.models.professional_profile import ProfessionalProfile
    from app.models.work_experience import WorkExperience
    from app.models.education import Education
    from app.models.project import Project
    from app.models.certification import Certification
    from app.models.language import Language
    from app.models.skill_evidence import SkillEvidence
    from app.models.job_application import JobApplication

class Candidate(Base):
    __tablename__ = "candidates"

    id: Mapped[int] = mapped_column(primary_key=True)

    full_name: Mapped[str] = mapped_column(String(255))

    email: Mapped[str | None] = mapped_column(
        String(255),
        nullable=True,
        unique=True,
    )

    phone: Mapped[str | None] = mapped_column(
        String(50),
        nullable=True,
    )

    location: Mapped[str | None] = mapped_column(
        String(150),
        nullable=True,
    )

    linkedin_url: Mapped[str | None] = mapped_column(
        String(500),
        nullable=True,
    )

    github_url: Mapped[str | None] = mapped_column(
        String(500),
        nullable=True,
    )

    portfolio_url: Mapped[str | None] = mapped_column(
        String(500),
        nullable=True,
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=datetime.utcnow,
    )

    resumes: Mapped[list["Resume"]] = relationship(
        back_populates="candidate",
        cascade="all, delete-orphan",
    )

    professional_profile: Mapped["ProfessionalProfile | None"] = relationship(
        back_populates="candidate",
        uselist=False,
        cascade="all, delete-orphan",
    )

    work_experiences: Mapped[list["WorkExperience"]] = relationship(
        back_populates="candidate",
        cascade="all, delete-orphan",
    )

    education: Mapped[list["Education"]] = relationship(
        back_populates="candidate",
        cascade="all, delete-orphan",
    )

    projects: Mapped[list["Project"]] = relationship(
        back_populates="candidate",
        cascade="all, delete-orphan",
    )

    certifications: Mapped[list["Certification"]] = relationship(
        back_populates="candidate",
        cascade="all, delete-orphan",
    )

    languages: Mapped[list["Language"]] = relationship(
        back_populates="candidate",
        cascade="all, delete-orphan",
    )

    skill_evidence: Mapped[list["SkillEvidence"]] = relationship(
        back_populates="candidate",
        cascade="all, delete-orphan",
    )

    job_applications: Mapped[list["JobApplication"]] = relationship(
    back_populates="candidate",
    cascade="all, delete-orphan",
    )