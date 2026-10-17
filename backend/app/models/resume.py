from datetime import datetime
from enum import Enum

from sqlalchemy import DateTime, Enum as SQLEnum, ForeignKey, Integer, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy import Text
from app.models.base import Base
from uuid import UUID, uuid4

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from app.models.candidate import Candidate
    from app.models.job_application import JobApplication
    from app.models.resume_batch import ResumeBatch
    from app.models.resume_flag import ResumeFlag

class ExtractionStatus(str, Enum):
    UPLOADED = "uploaded"
    PROCESSING = "processing"
    COMPLETED = "completed"
    FAILED = "failed"


class Resume(Base):
    __tablename__ = "resumes"

    __table_args__ = (
        UniqueConstraint(
            "source_system",
            "source_external_id",
            "source_content_sha256",
            name="uq_resume_source_employee_content",
        ),
    )

    id: Mapped[int] = mapped_column(primary_key=True)

    source_document_id: Mapped[UUID] = mapped_column(
        default=uuid4,
        unique=True,
        nullable=False,
        index=True,
    )

    candidate_id: Mapped[int] = mapped_column(
        ForeignKey("candidates.id"),
        nullable=True,
        index=True,
    )

    source_system: Mapped[str | None] = mapped_column(
        String(100),
        nullable=True,
    )

    source_external_id: Mapped[str | None] = mapped_column(
        String(255),
        nullable=True,
    )

    source_content_sha256: Mapped[str | None] = mapped_column(
        String(64),
        nullable=True,
    )

    batch_id: Mapped[int | None] = mapped_column(
        ForeignKey("resume_batches.id"),
        nullable=True,
        index=True,
    )

    original_filename: Mapped[str] = mapped_column(
        String(255),
        nullable=False,
    )

    file_type: Mapped[str] = mapped_column(
        String(50),
        nullable=False,
    )

    file_size: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
    )

    storage_path: Mapped[str | None] = mapped_column(
        String(500),
        nullable=True,
    )


    raw_text: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
    )

    upload_timestamp: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=datetime.utcnow,
    )

    extraction_timestamp: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )

    extraction_status: Mapped[ExtractionStatus] = mapped_column(
        SQLEnum(ExtractionStatus),
        default=ExtractionStatus.UPLOADED,
        nullable=False,
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=datetime.utcnow,
    )

    candidate: Mapped["Candidate"] = relationship(
    back_populates="resumes",
    )

    batch: Mapped["ResumeBatch | None"] = relationship(
        back_populates="resumes",
    )

    job_applications: Mapped[list["JobApplication"]] = relationship(
    back_populates="resume",
    )

    resume_flags: Mapped[list["ResumeFlag"]] = relationship(
        back_populates="resume",
        cascade="all, delete-orphan",
    )