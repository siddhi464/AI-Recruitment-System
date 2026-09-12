from datetime import datetime
from enum import Enum

from sqlalchemy import DateTime, Enum as SQLEnum, Integer, ForeignKey
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from app.models.resume import Resume
    from app.models.job import Job


class ResumeBatchStatus(str, Enum):
    UPLOADING = "uploading"
    UPLOADED = "uploaded"
    PROCESSING = "processing"
    COMPLETED = "completed"
    PARTIALLY_COMPLETED = "partially_completed"
    FAILED = "failed"


class ResumeBatch(Base):
    __tablename__ = "resume_batches"

    id: Mapped[int] = mapped_column(primary_key=True)
    
    job_id: Mapped[int | None] = mapped_column(
        ForeignKey("jobs.id"),
        nullable=True,
        index=True,
    )

    status: Mapped[ResumeBatchStatus] = mapped_column(
        SQLEnum(ResumeBatchStatus),
        default=ResumeBatchStatus.UPLOADING,
        nullable=False,
        index=True,
    )

    total_files: Mapped[int] = mapped_column(
        Integer,
        default=0,
        nullable=False,
    )

    successful_uploads: Mapped[int] = mapped_column(
        Integer,
        default=0,
        nullable=False,
    )

    failed_uploads: Mapped[int] = mapped_column(
        Integer,
        default=0,
        nullable=False,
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

    resumes: Mapped[list["Resume"]] = relationship(
        back_populates="batch",
    )

    job: Mapped["Job | None"] = relationship(
        back_populates="resume_batches",
    )