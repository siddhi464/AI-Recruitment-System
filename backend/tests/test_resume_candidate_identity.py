from types import SimpleNamespace

import pytest

from app.models.candidate import Candidate
from app.services.candidate_service import resolve_resume_candidate
from app.services.resume_persistence import _apply_resume_identity


def test_preassociated_resume_uses_its_candidate_even_if_email_differs(
    db_session,
):
    employee = Candidate(
        full_name="Internal Employee",
        email="employee@hcltech.com",
    )
    other_candidate = Candidate(
        full_name="Other Candidate",
        email="other@example.test",
    )
    db_session.add_all([employee, other_candidate])
    db_session.flush()

    candidate, preserve_identity = resolve_resume_candidate(
        db=db_session,
        candidate_id=employee.id,
        full_name="Name Extracted From Resume",
        email="other@example.test",
    )

    assert candidate.id == employee.id
    assert preserve_identity is True


def test_unassociated_resume_still_resolves_by_email(db_session):
    existing = Candidate(
        full_name="Existing Candidate",
        email="existing@example.test",
    )
    db_session.add(existing)
    db_session.flush()

    candidate, preserve_identity = resolve_resume_candidate(
        db=db_session,
        candidate_id=None,
        full_name="Extracted Name",
        email="existing@example.test",
    )

    assert candidate.id == existing.id
    assert preserve_identity is False


def test_unassociated_resume_without_email_is_rejected(db_session):
    with pytest.raises(ValueError, match="No email address"):
        resolve_resume_candidate(
            db=db_session,
            candidate_id=None,
            full_name="Extracted Name",
            email=None,
        )


def test_missing_preassociated_candidate_is_rejected(db_session):
    with pytest.raises(ValueError, match="associated candidate"):
        resolve_resume_candidate(
            db=db_session,
            candidate_id=999999,
            full_name="Extracted Name",
            email=None,
        )


def test_resume_identity_does_not_overwrite_internal_employee_fields():
    candidate = SimpleNamespace(
        full_name="Employee Name",
        email="employee@hcltech.com",
        phone="1111111111",
        location="Employee Location",
        linkedin_url=None,
        github_url=None,
        portfolio_url=None,
    )
    identity = SimpleNamespace(
        full_name="Different Resume Name",
        email="different@example.test",
        phone="2222222222",
        location="Different Location",
        linkedin_url="https://linkedin.example/profile",
        github_url=None,
        portfolio_url=None,
    )

    _apply_resume_identity(
        candidate,
        identity,
        preserve_core_identity=True,
    )

    assert candidate.full_name == "Employee Name"
    assert candidate.email == "employee@hcltech.com"
    assert candidate.phone == "1111111111"
    assert candidate.location == "Employee Location"
    assert candidate.linkedin_url == "https://linkedin.example/profile"


def test_regular_resume_updates_candidate_identity():
    candidate = SimpleNamespace(
        full_name="Old Name",
        email="old@example.test",
        phone=None,
        location=None,
        linkedin_url=None,
        github_url=None,
        portfolio_url=None,
    )
    identity = SimpleNamespace(
        full_name="New Name",
        email=" NEW@EXAMPLE.TEST ",
        phone="3333333333",
        location="New Location",
        linkedin_url=None,
        github_url=None,
        portfolio_url=None,
    )

    _apply_resume_identity(
        candidate,
        identity,
        preserve_core_identity=False,
    )

    assert candidate.full_name == "New Name"
    assert candidate.email == "new@example.test"
    assert candidate.phone == "3333333333"
    assert candidate.location == "New Location"