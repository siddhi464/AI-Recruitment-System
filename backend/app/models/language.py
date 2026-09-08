from sqlalchemy import ForeignKey, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from app.models.candidate import Candidate

class Language(Base):
    __tablename__ = "languages"

    id: Mapped[int] = mapped_column(primary_key=True)

    candidate_id: Mapped[int] = mapped_column(
        ForeignKey("candidates.id"),
        nullable=False,
        index=True,
    )

    language: Mapped[str] = mapped_column(
        String(100),
        nullable=False,
    )

    proficiency: Mapped[str | None] = mapped_column(
        String(100),
        nullable=True,
    )

    candidate: Mapped["Candidate"] = relationship(
    back_populates="languages",
    )