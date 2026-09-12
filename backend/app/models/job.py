from datetime import datetime
from uuid import UUID, uuid4
from sqlalchemy import DateTime, Integer, Numeric, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from app.models.job_skill import JobSkill
    from app.models.job_requirement import JobRequirement
    from app.models.job_education import JobEducation
    from app.models.job_application import JobApplication
    from app.models.resume_batch import ResumeBatch

from app.models.base import Base


class Job(Base):
    __tablename__ = "jobs"

    id: Mapped[int] = mapped_column(
        primary_key=True
    )

    source_document_id: Mapped[UUID | None] = mapped_column(
        unique=True,
        nullable=True,
        index=True,
    )

    title: Mapped[str] = mapped_column(
        String(255),
        nullable=False,
    )

    department: Mapped[str | None] = mapped_column(
        String(150),
        nullable=True,
    )

    location: Mapped[str | None] = mapped_column(
        String(150),
        nullable=True,
    )

    employment_type: Mapped[str | None] = mapped_column(
        String(50),
        nullable=True,
    )

    min_experience_years: Mapped[float | None] = mapped_column(
        Numeric(4, 1),
        nullable=True,
    )

    max_experience_years: Mapped[float | None] = mapped_column(
        Numeric(4, 1),
        nullable=True,
    )

    salary_min: Mapped[float | None] = mapped_column(
        Numeric(12, 2),
        nullable=True,
    )

    salary_max: Mapped[float | None] = mapped_column(
        Numeric(12, 2),
        nullable=True,
    )

    salary_currency: Mapped[str | None] = mapped_column(
        String(10),
        nullable=True,
    )

    work_authorization: Mapped[str | None] = mapped_column(
        String(255),
        nullable=True,
    )

    number_of_openings: Mapped[int | None] = mapped_column(
        Integer,
        nullable=True,
    )

    description: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
    )

    raw_text: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
    )

    status: Mapped[str] = mapped_column(
        String(50),
        nullable=False,
        default="draft",
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=datetime.utcnow,
    )

    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=datetime.utcnow,
        onupdate=datetime.utcnow,
    )

    closed_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )

    skills: Mapped[list["JobSkill"]] = relationship(
        back_populates="job",
        cascade="all, delete-orphan",
    )

    requirements: Mapped[list["JobRequirement"]] = relationship(
        back_populates="job",
        cascade="all, delete-orphan",
    )

    education: Mapped[list["JobEducation"]] = relationship(
        back_populates="job",
        cascade="all, delete-orphan",
    )

    applications: Mapped[list["JobApplication"]] = relationship(
    back_populates="job",
    cascade="all, delete-orphan",
    )

    resume_batches: Mapped[list["ResumeBatch"]] = relationship(
        back_populates="job",
    )