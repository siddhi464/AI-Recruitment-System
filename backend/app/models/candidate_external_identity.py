from sqlalchemy import (
    DateTime,
    ForeignKey,
    String,
    UniqueConstraint,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base


class CandidateExternalIdentity(Base):
    __tablename__ = "candidate_external_identities"

    __table_args__ = (
        UniqueConstraint(
            "source_system",
            "external_id",
            name="uq_candidate_external_identity_source_external",
        ),
    )

    id: Mapped[int] = mapped_column(primary_key=True)

    candidate_id: Mapped[int] = mapped_column(
        ForeignKey("candidates.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )

    source_system: Mapped[str] = mapped_column(
        String(100),
        nullable=False,
    )

    # Stored as text so identifiers such as 00123456 keep their leading zero.
    external_id: Mapped[str] = mapped_column(
        String(255),
        nullable=False,
    )

    created_at: Mapped[object] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
    )

    last_seen_at: Mapped[object] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
    )