from sqlalchemy import ForeignKey, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base
from app.schemas.resume import CertificationStatus
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from app.models.candidate import Candidate

class Certification(Base):
    __tablename__ = "certifications"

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

    normalized_name: Mapped[str | None] = mapped_column(
        String(255),
        nullable=True,
    )

    issuing_organization: Mapped[str | None] = mapped_column(
        String(255),
        nullable=True,
    )

    issue_date: Mapped[str | None] = mapped_column(
        String(50),
        nullable=True,
    )

    expiration_date: Mapped[str | None] = mapped_column(
        String(50),
        nullable=True,
    )

    credential_id: Mapped[str | None] = mapped_column(
        String(150),
        nullable=True,
    )

    credential_url: Mapped[str | None] = mapped_column(
        String(500),
        nullable=True,
    )

    status: Mapped[CertificationStatus] = mapped_column(
        String(50),
        nullable=False,
        default=CertificationStatus.UNKNOWN,
    )

    candidate: Mapped["Candidate"] = relationship(
    back_populates="certifications",
    )