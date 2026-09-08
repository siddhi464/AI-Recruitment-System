from sqlalchemy.orm import Session

from app.models.candidate import Candidate


def resolve_candidate(
    db: Session,
    full_name: str,
    email: str | None,
) -> Candidate:
    """
    Find an existing candidate by email or create a new candidate.

    Email is the primary identity key when available.
    If the resume does not contain an email, a new candidate is created.
    """

    normalized_email = (
        email.strip().lower()
        if email
        else None
    )

    # ---------------------------------------------------------
    # 1. Try to find existing candidate by email
    # ---------------------------------------------------------

    if normalized_email:
        candidate = (
            db.query(Candidate)
            .filter(
                Candidate.email == normalized_email
            )
            .first()
        )

        if candidate:
            return candidate

    # ---------------------------------------------------------
    # 2. Create new candidate
    # ---------------------------------------------------------

    candidate = Candidate(
        full_name=full_name,
        email=normalized_email,
    )

    db.add(candidate)
    db.flush()

    return candidate