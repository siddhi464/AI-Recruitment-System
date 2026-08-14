from typing import TYPE_CHECKING

from sqlalchemy import ARRAY, Boolean, Float, ForeignKey, Integer, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base

if TYPE_CHECKING:
    from app.models.candidate import Candidate
    from app.models.skill import Skill


class SkillEvidence(Base):
    __tablename__ = "skill_evidence"

    id: Mapped[int] = mapped_column(primary_key=True)

    candidate_id: Mapped[int] = mapped_column(
        ForeignKey("candidates.id"),
        nullable=False,
        index=True,
    )

    skill_id: Mapped[int] = mapped_column(
        ForeignKey("skills.id"),
        nullable=False,
        index=True,
    )

    aliases_detected: Mapped[list[str]] = mapped_column(
        ARRAY(String),
        nullable=False,
        default=list,
    )

    years_of_experience: Mapped[float | None] = mapped_column(
        Float,
        nullable=True,
    )

    last_used: Mapped[str | None] = mapped_column(
        String(50),
        nullable=True,
    )

    proficiency: Mapped[str | None] = mapped_column(
        String(100),
        nullable=True,
    )

    evidence_count: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        default=0,
    )

    explicit: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
        default=True,
    )

    candidate: Mapped["Candidate"] = relationship(
        back_populates="skill_evidence",
    )

    skill: Mapped["Skill"] = relationship(
        back_populates="evidence",
    )