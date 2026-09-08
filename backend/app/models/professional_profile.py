from sqlalchemy import ARRAY, Float, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base
from app.schemas.resume import SeniorityLevel
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from app.models.candidate import Candidate

class ProfessionalProfile(Base):
    __tablename__ = "professional_profiles"

    id: Mapped[int] = mapped_column(primary_key=True)

    candidate_id: Mapped[int] = mapped_column(
        ForeignKey("candidates.id"),
        nullable=False,
        unique=True,
        index=True,
    )

    professional_summary: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
    )

    current_job_title: Mapped[str | None] = mapped_column(
        String(150),
        nullable=True,
    )

    seniority_level: Mapped[SeniorityLevel] = mapped_column(
        String(50),
        nullable=False,
        default=SeniorityLevel.UNKNOWN,
    )

    total_experience_years: Mapped[float | None] = mapped_column(
        Float,
        nullable=True,
    )

    primary_roles: Mapped[list[str]] = mapped_column(
        ARRAY(String),
        nullable=False,
        default=list,
    )

    industries: Mapped[list[str]] = mapped_column(
        ARRAY(String),
        nullable=False,
        default=list,
    )

    domains: Mapped[list[str]] = mapped_column(
        ARRAY(String),
        nullable=False,
        default=list,
    )

    career_focus: Mapped[list[str]] = mapped_column(
        ARRAY(String),
        nullable=False,
        default=list,
    )

    candidate: Mapped["Candidate"] = relationship(
    back_populates="professional_profile",
    )