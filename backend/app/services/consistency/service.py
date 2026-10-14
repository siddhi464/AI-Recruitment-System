from sqlalchemy.orm import Session

from app.models.resume import Resume
from app.models.resume_flag import (
    ResumeFlag,
    ResumeFlagSeverity,
    ResumeFlagSource,
    ResumeFlagStatus,
    ResumeFlagType,
)

from app.services.consistency.ai import run_ai_consistency_checks
from app.services.consistency.deterministic import (
    run_deterministic_checks,
)


def _create_flag(
    db: Session,
    resume_id: int,
    flag_type: ResumeFlagType,
    severity: ResumeFlagSeverity,
    title: str,
    description: str,
    evidence: list[dict],
    source: ResumeFlagSource,
) -> ResumeFlag:
    """
    Create a ResumeFlag database record.

    The flag starts in OPEN status because it has not
    yet been reviewed by a recruiter.
    """

    flag = ResumeFlag(
        resume_id=resume_id,
        flag_type=flag_type,
        severity=severity,
        title=title,
        description=description,
        evidence=evidence,
        source=source,
        status=ResumeFlagStatus.OPEN,
    )

    db.add(flag)

    return flag


def run_consistency_checks(
    db: Session,
    resume: Resume,
    profile,
) -> list[ResumeFlag]:
    """
    Run deterministic and AI-assisted consistency checks
    for a resume and persist the resulting flags.

    Existing OPEN flags for this resume are removed before
    inserting the new results so repeated processing does
    not create duplicate flags.
    """

    # ---------------------------------------------------------
    # Remove previous open flags
    # ---------------------------------------------------------

    existing_flags = (
        db.query(ResumeFlag)
        .filter(
            ResumeFlag.resume_id == resume.id,
            ResumeFlag.status == ResumeFlagStatus.OPEN,
        )
        .all()
    )

    for flag in existing_flags:
        db.delete(flag)

    

    # ---------------------------------------------------------
    # Deterministic checks
    # ---------------------------------------------------------
    # deterministic
    deterministic_results = run_deterministic_checks(
        profile.work_experience,
        profile.education,
    )
    print("\n========== CONSISTENCY DEBUG ==========")
    print("Resume ID:", resume.id)
    print("Work experience:")
    for experience in profile.work_experience:
        print(
            experience.company,
            "|",
            experience.start_date,
            "->",
            experience.end_date,
            "| current:",
            experience.is_current,
            "| precision:",
            experience.date_precision,
        )

    print("\nDeterministic results:")
    for result in deterministic_results:
        print(
            result.flag_type,
            "|",
            result.title,
        )

    print("=======================================\n")

    # ---------------------------------------------------------
    # AI checks
    # ---------------------------------------------------------

    ai_results = run_ai_consistency_checks(profile)

    # ---------------------------------------------------------
    # Persist all results
    # ---------------------------------------------------------

    persisted_flags: list[ResumeFlag] = []

    for result in deterministic_results:
        flag = _create_flag(
            db=db,
            resume_id=resume.id,
            flag_type=result.flag_type,
            severity=result.severity,
            title=result.title,
            description=result.description,
            evidence=result.evidence,
            source=result.source,
        )

        persisted_flags.append(flag)

    for result in ai_results:
        try:
            flag_type = ResumeFlagType(result.flag_type)
            severity = ResumeFlagSeverity(result.severity)
            source = ResumeFlagSource(result.source)
        except ValueError:
            # Ignore AI results that do not match our allowed
            # database enum values.
            continue

        flag = _create_flag(
            db=db,
            resume_id=resume.id,
            flag_type=flag_type,
            severity=severity,
            title=result.title,
            description=result.description,
            evidence=result.evidence,
            source=source,
        )

        persisted_flags.append(flag)

    db.flush()

    return persisted_flags