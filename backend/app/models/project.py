from sqlalchemy import ARRAY, ForeignKey, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base
from app.schemas.resume import ProjectType
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from app.models.candidate import Candidate

class Project(Base):
    __tablename__ = "projects"

    id: Mapped[int] = mapped_column(primary_key=True)

    candidate_id: Mapped[int] = mapped_column(
        ForeignKey("candidates.id"),
        nullable=False,
        index=True,
    )

    name: Mapped[str] = mapped_column(
        String(255),
        nullable=False,
    )

    description: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
    )

    technologies: Mapped[list[str]] = mapped_column(
        ARRAY(String),
        nullable=False,
        default=list,
    )

    skills: Mapped[list[str]] = mapped_column(
        ARRAY(String),
        nullable=False,
        default=list,
    )

    domain: Mapped[str | None] = mapped_column(
        String(100),
        nullable=True,
    )

    role: Mapped[str | None] = mapped_column(
        String(150),
        nullable=True,
    )

    start_date: Mapped[str | None] = mapped_column(
        String(50),
        nullable=True,
    )

    end_date: Mapped[str | None] = mapped_column(
        String(50),
        nullable=True,
    )

    outcomes: Mapped[list[str]] = mapped_column(
        ARRAY(String),
        nullable=False,
        default=list,
    )

    url: Mapped[str | None] = mapped_column(
        String(500),
        nullable=True,
    )

    project_type: Mapped[ProjectType] = mapped_column(
        String(50),
        nullable=False,
        default=ProjectType.UNKNOWN,
    )

    candidate: Mapped["Candidate"] = relationship(
    back_populates="projects",
    )