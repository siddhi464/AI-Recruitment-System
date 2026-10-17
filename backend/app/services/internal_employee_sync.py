from dataclasses import dataclass, field
from datetime import datetime, timezone

from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.integrations.employee_source import EmployeeSource
from app.models.candidate import Candidate
from app.models.candidate_external_identity import CandidateExternalIdentity


@dataclass
class EmployeeSyncReport:
    created: int = 0
    updated: int = 0
    unchanged: int = 0
    conflicts: int = 0
    errors: list[str] = field(default_factory=list)


def _clean_optional(value: str | None) -> str | None:
    if value is None:
        return None
    value = value.strip()
    return value or None


def sync_employees(
    db: Session,
    source: EmployeeSource,
) -> EmployeeSyncReport:
    """
    Import employee metadata into candidates.

    The caller owns the database transaction and must commit or roll back.
    Missing source records are not deleted or marked inactive.
    """
    report = EmployeeSyncReport()

    source_system = source.source_system.strip()
    if not source_system:
        raise ValueError("Employee source must have a non-empty source_system.")

    seen_ids: set[str] = set()

    for record in source.iter_employees():
        external_id = record.external_id.strip()
        full_name = record.full_name.strip()
        email = _clean_optional(record.email)
        email = email.lower() if email else None
        phone = _clean_optional(record.phone)
        location = _clean_optional(record.location)

        if not external_id or not full_name:
            report.conflicts += 1
            report.errors.append(
                "Skipped a record because employee ID or full name was empty."
            )
            continue

        if external_id in seen_ids:
            report.conflicts += 1
            report.errors.append(
                "Skipped a duplicate employee ID in this source listing."
            )
            continue
        seen_ids.add(external_id)

        try:
            with db.begin_nested():
                identity = (
                    db.query(CandidateExternalIdentity)
                    .filter(
                        CandidateExternalIdentity.source_system == source_system,
                        CandidateExternalIdentity.external_id == external_id,
                    )
                    .one_or_none()
                )

                if identity is None:
                    # Don’t silently merge an imported employee into a
                    # candidate merely because their email addresses match.
                    if email and db.query(Candidate.id).filter(
                        Candidate.email == email
                    ).first():
                        report.conflicts += 1
                        report.errors.append(
                            "Skipped an employee whose email already belongs "
                            "to another candidate; manual identity review is needed."
                        )
                        continue

                    candidate = Candidate(
                        full_name=full_name,
                        email=email,
                        phone=phone,
                        location=location,
                    )
                    db.add(candidate)
                    db.flush()

                    db.add(
                        CandidateExternalIdentity(
                            candidate_id=candidate.id,
                            source_system=source_system,
                            external_id=external_id,
                        )
                    )
                    db.flush()
                    report.created += 1
                    continue

                candidate = db.get(Candidate, identity.candidate_id)
                if candidate is None:
                    report.conflicts += 1
                    report.errors.append(
                        "Skipped an employee whose identity mapping has no "
                        "matching candidate."
                    )
                    continue

                if email:
                    email_owner = (
                        db.query(Candidate.id)
                        .filter(
                            Candidate.email == email,
                            Candidate.id != candidate.id,
                        )
                        .first()
                    )
                    if email_owner:
                        report.conflicts += 1
                        report.errors.append(
                            "Skipped an email update because that email belongs "
                            "to another candidate."
                        )
                        continue

                changed = False

                # Provided source values update these fields. Missing optional
                # values leave existing candidate values untouched.
                for attribute, value in (
                    ("full_name", full_name),
                    ("email", email),
                    ("phone", phone),
                    ("location", location),
                ):
                    if value is not None and getattr(candidate, attribute) != value:
                        setattr(candidate, attribute, value)
                        changed = True

                identity.last_seen_at = datetime.now(timezone.utc)
                db.flush()

                if changed:
                    report.updated += 1
                else:
                    report.unchanged += 1

        except IntegrityError:
            # The savepoint rolls back only this record. Other records can
            # still be synchronized in the caller's transaction.
            report.conflicts += 1
            report.errors.append(
                "Skipped a record because it conflicted with an existing "
                "database constraint."
            )

    return report