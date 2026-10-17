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


def resolve_resume_candidate(
    db: Session,
    candidate_id: int | None,
    full_name: str,
    email: str | None,
) -> tuple[Candidate, bool]:
    """
    Return the pre-associated candidate when candidate_id is set.
    Otherwise, use the existing email-based resolution for uploaded resumes.

    The boolean indicates whether candidate identity fields should be
    preserved from the existing candidate record.
    """
    if candidate_id is not None:
        candidate = db.get(Candidate, candidate_id)

        if candidate is None:
            raise ValueError(
                "The resume's associated candidate could not be found."
            )

        return candidate, True

    if not email:
        raise ValueError(
            "No email address could be extracted from the resume. "
            "The candidate cannot be identified automatically."
        )

    return resolve_candidate(
        db=db,
        full_name=full_name,
        email=email,
    ), False