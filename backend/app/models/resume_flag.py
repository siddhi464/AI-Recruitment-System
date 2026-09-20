from datetime import datetime
from enum import Enum

from sqlalchemy import (
    DateTime,
    Enum as SQLEnum,
    ForeignKey,
    Integer,
    JSON,
    String,
    Text,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from app.models.resume import Resume


class ResumeFlagType(str, Enum):
    EMPLOYMENT_DATE_OVERLAP = "employment_date_overlap"
    EMPLOYMENT_CHRONOLOGY = "employment_chronology"
    DUPLICATE_EMPLOYMENT = "duplicate_employment"
    CONFLICTING_EMPLOYMENT_DATES = "conflicting_employment_dates"
    EDUCATION_WORK_TIMELINE = "education_work_timeline"
    INVALID_DATE_RANGE = "invalid_date_range"
    DUPLICATE_EDUCATION = "duplicate_education"
    UNSUPPORTED_EXPERIENCE_CLAIM = "unsupported_experience_claim"



class ResumeFlagSeverity(str, Enum):
    INFO = "info"
    WARNING = "warning"


class ResumeFlagSource(str, Enum):
    DETERMINISTIC = "deterministic"
    AI = "ai"


class ResumeFlagStatus(str, Enum):
    OPEN = "open"
    REVIEWED = "reviewed"
    DISMISSED = "dismissed"


class ResumeFlag(Base):
    __tablename__ = "resume_flags"

    id: Mapped[int] = mapped_column(
        primary_key=True,
    )

    resume_id: Mapped[int] = mapped_column(
        ForeignKey("resumes.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )

    flag_type: Mapped[ResumeFlagType] = mapped_column(
        SQLEnum(ResumeFlagType),
        nullable=False,
        index=True,
    )

    severity: Mapped[ResumeFlagSeverity] = mapped_column(
        SQLEnum(ResumeFlagSeverity),
        nullable=False,
        default=ResumeFlagSeverity.WARNING,
    )

    title: Mapped[str] = mapped_column(
        String(255),
        nullable=False,
    )

    description: Mapped[str] = mapped_column(
        Text,
        nullable=False,
    )

    evidence: Mapped[list | None] = mapped_column(
        JSON,
        nullable=True,
    )

    source: Mapped[ResumeFlagSource] = mapped_column(
        SQLEnum(ResumeFlagSource),
        nullable=False,
    )

    status: Mapped[ResumeFlagStatus] = mapped_column(
        SQLEnum(ResumeFlagStatus),
        nullable=False,
        default=ResumeFlagStatus.OPEN,
        index=True,
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=datetime.utcnow,
        nullable=False,
    )

    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=datetime.utcnow,
        onupdate=datetime.utcnow,
        nullable=False,
    )

    resume: Mapped["Resume"] = relationship(
        back_populates="resume_flags",
    )