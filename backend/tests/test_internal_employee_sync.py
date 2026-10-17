from app.integrations.employee_source import EmployeeRecord, ResumeDocument
from app.models.candidate import Candidate
from app.models.candidate_external_identity import CandidateExternalIdentity
from app.services.internal_employee_sync import sync_employees


class FakeEmployeeSource:
    source_system = "test_hr_source"

    def __init__(self, employees):
        self.employees = employees

    def iter_employees(self):
        return iter(self.employees)

    def open_resume(self, resume_reference: str) -> ResumeDocument | None:
        return None


def employee(
    external_id="00123456",
    full_name="Test Employee",
    email="employee@example.test",
    phone="1234567890",
    location="Test City",
):
    return EmployeeRecord(
        external_id=external_id,
        full_name=full_name,
        email=email,
        phone=phone,
        location=location,
    )


def test_sync_creates_candidate_and_external_identity(db_session):
    source = FakeEmployeeSource([employee()])

    report = sync_employees(db_session, source)

    assert report.created == 1
    assert report.updated == 0
    assert report.conflicts == 0

    identity = (
        db_session.query(CandidateExternalIdentity)
        .filter_by(
            source_system="test_hr_source",
            external_id="00123456",
        )
        .one()
    )
    candidate = db_session.get(Candidate, identity.candidate_id)

    assert candidate is not None
    assert candidate.full_name == "Test Employee"
    assert candidate.email == "employee@example.test"
    assert candidate.phone == "1234567890"
    assert candidate.location == "Test City"


def test_sync_is_repeatable_and_updates_source_values(db_session):
    identity_key = {
        "source_system": "test_hr_source",
        "external_id": "00123456",
    }

    first_report = sync_employees(
        db_session,
        FakeEmployeeSource([employee()]),
    )
    identity = (
        db_session.query(CandidateExternalIdentity)
        .filter_by(**identity_key)
        .one()
    )

    second_report = sync_employees(
        db_session,
        FakeEmployeeSource(
            [
                employee(
                    full_name="Updated Test Employee",
                    phone="0987654321",
                )
            ]
        ),
    )

    candidate = db_session.get(Candidate, identity.candidate_id)

    assert first_report.created == 1
    assert second_report.updated == 1
    assert second_report.created == 0
    assert candidate.full_name == "Updated Test Employee"
    assert candidate.phone == "0987654321"

    identity_count = (
        db_session.query(CandidateExternalIdentity)
        .filter_by(**identity_key)
        .count()
    )
    assert identity_count == 1


def test_email_already_used_by_another_candidate_is_reported(db_session):
    db_session.add(
        Candidate(
            full_name="Existing Candidate",
            email="employee@example.test",
        )
    )
    db_session.flush()

    report = sync_employees(
        db_session,
        FakeEmployeeSource([employee()]),
    )

    assert report.created == 0
    assert report.conflicts == 1
    assert (
        db_session.query(CandidateExternalIdentity)
        .filter_by(
            source_system="test_hr_source",
            external_id="00123456",
        )
        .count()
        == 0
    )


def test_duplicate_employee_id_in_one_listing_is_reported(db_session):
    report = sync_employees(
        db_session,
        FakeEmployeeSource(
            [
                employee(),
                employee(full_name="Duplicate Record"),
            ]
        ),
    )

    assert report.created == 1
    assert report.conflicts == 1
    assert (
        db_session.query(CandidateExternalIdentity)
        .filter_by(
            source_system="test_hr_source",
            external_id="00123456",
        )
        .count()
        == 1
    )


def test_employee_missing_from_later_listing_is_not_deleted(db_session):
    sync_employees(db_session, FakeEmployeeSource([employee()]))

    empty_sync_report = sync_employees(
        db_session,
        FakeEmployeeSource([]),
    )

    identity = (
        db_session.query(CandidateExternalIdentity)
        .filter_by(
            source_system="test_hr_source",
            external_id="00123456",
        )
        .one()
    )

    assert empty_sync_report.created == 0
    assert empty_sync_report.updated == 0
    assert db_session.get(Candidate, identity.candidate_id) is not None