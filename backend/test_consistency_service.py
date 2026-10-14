from types import SimpleNamespace

from app.models.resume_flag import (
    ResumeFlag,
    ResumeFlagSeverity,
    ResumeFlagSource,
    ResumeFlagStatus,
    ResumeFlagType,
)
from app.services.consistency.service import run_consistency_checks


# ============================================================
# Test helpers
# ============================================================


class FakeQuery:
    def __init__(self, results):
        self.results = results
        self.filters = []

    def filter(self, *args):
        self.filters.extend(args)
        return self

    def all(self):
        results = list(self.results)

        for condition in self.filters:
            left = getattr(condition, "left", None)
            right = getattr(condition, "right", None)

            if left is None or right is None:
                continue

            if left.key == "resume_id":
                results = [
                    flag
                    for flag in results
                    if flag.resume_id == right.value
                ]

            elif left.key == "status":
                results = [
                    flag
                    for flag in results
                    if flag.status == right.value
                ]

        return results


class FakeSession:
    def __init__(self, existing_flags=None):
        self.existing_flags = existing_flags or []
        self.added = []
        self.deleted = []
        self.flushed = False

    def query(self, model):
        return FakeQuery(self.existing_flags)

    def add(self, obj):
        self.added.append(obj)

    def delete(self, obj):
        self.deleted.append(obj)

    def flush(self):
        self.flushed = True


def make_resume():
    return SimpleNamespace(id=96)


def make_profile():
    return SimpleNamespace(
        work_experience=[],
        education=[],
    )


# ============================================================
# Persistence tests
# ============================================================


def test_persists_deterministic_and_ai_flags(monkeypatch):
    db = FakeSession()

    deterministic_result = SimpleNamespace(
        flag_type=ResumeFlagType.INVALID_DATE_RANGE,
        severity=ResumeFlagSeverity.WARNING,
        title="Invalid employment date range",
        description="End date occurs before start date.",
        evidence=[
            {
                "source": "work_experience",
                "detail": "2022 to 2020",
            }
        ],
        source=ResumeFlagSource.DETERMINISTIC,
    )

    ai_result = SimpleNamespace(
        flag_type="unsupported_experience_claim",
        severity="warning",
        title="Experience claim needs review",
        description=(
            "The claimed experience is not fully "
            "supported by the employment history."
        ),
        evidence=[
            {
                "source": "professional_profile",
                "detail": "12 years claimed",
            }
        ],
        source="ai",
    )

    monkeypatch.setattr(
        "app.services.consistency.service.run_deterministic_checks",
        lambda work_experience, education: [
            deterministic_result
        ],
    )

    monkeypatch.setattr(
        "app.services.consistency.service.run_ai_consistency_checks",
        lambda profile: [ai_result],
    )

    flags = run_consistency_checks(
        db=db,
        resume=make_resume(),
        profile=make_profile(),
    )

    assert len(flags) == 2
    assert len(db.added) == 2
    assert db.flushed is True

    deterministic_flag = db.added[0]
    ai_flag = db.added[1]

    assert isinstance(deterministic_flag, ResumeFlag)
    assert isinstance(ai_flag, ResumeFlag)

    assert (
        deterministic_flag.flag_type
        == ResumeFlagType.INVALID_DATE_RANGE
    )

    assert (
        deterministic_flag.source
        == ResumeFlagSource.DETERMINISTIC
    )

    assert (
        deterministic_flag.severity
        == ResumeFlagSeverity.WARNING
    )

    assert deterministic_flag.status == ResumeFlagStatus.OPEN

    assert (
        ai_flag.flag_type
        == ResumeFlagType.UNSUPPORTED_EXPERIENCE_CLAIM
    )

    assert ai_flag.source == ResumeFlagSource.AI
    assert ai_flag.severity == ResumeFlagSeverity.WARNING
    assert ai_flag.status == ResumeFlagStatus.OPEN


def test_invalid_ai_enum_value_is_ignored(monkeypatch):
    db = FakeSession()

    invalid_ai_result = SimpleNamespace(
        flag_type="not_a_real_flag",
        severity="warning",
        title="Invalid AI flag",
        description="Should not be persisted.",
        evidence=[],
        source="ai",
    )

    monkeypatch.setattr(
        "app.services.consistency.service.run_deterministic_checks",
        lambda work_experience, education: [],
    )

    monkeypatch.setattr(
        "app.services.consistency.service.run_ai_consistency_checks",
        lambda profile: [invalid_ai_result],
    )

    flags = run_consistency_checks(
        db=db,
        resume=make_resume(),
        profile=make_profile(),
    )

    assert flags == []
    assert db.added == []
    assert db.flushed is True


def test_existing_open_flags_are_replaced(monkeypatch):
    old_flag = ResumeFlag(
        resume_id=96,
        flag_type=ResumeFlagType.INVALID_DATE_RANGE,
        severity=ResumeFlagSeverity.WARNING,
        title="Old flag",
        description="Old description",
        evidence=[],
        source=ResumeFlagSource.DETERMINISTIC,
        status=ResumeFlagStatus.OPEN,
    )

    db = FakeSession(existing_flags=[old_flag])

    monkeypatch.setattr(
        "app.services.consistency.service.run_deterministic_checks",
        lambda work_experience, education: [],
    )

    monkeypatch.setattr(
        "app.services.consistency.service.run_ai_consistency_checks",
        lambda profile: [],
    )

    flags = run_consistency_checks(
        db=db,
        resume=make_resume(),
        profile=make_profile(),
    )

    assert flags == []
    assert db.deleted == [old_flag]
    assert db.added == []
    assert db.flushed is True


def test_reviewed_flags_are_preserved(monkeypatch):
    reviewed_flag = ResumeFlag(
        resume_id=96,
        flag_type=ResumeFlagType.INVALID_DATE_RANGE,
        severity=ResumeFlagSeverity.WARNING,
        title="Reviewed flag",
        description="Already reviewed.",
        evidence=[],
        source=ResumeFlagSource.DETERMINISTIC,
        status=ResumeFlagStatus.REVIEWED,
    )

    db = FakeSession(existing_flags=[reviewed_flag])

    monkeypatch.setattr(
        "app.services.consistency.service.run_deterministic_checks",
        lambda work_experience, education: [],
    )

    monkeypatch.setattr(
        "app.services.consistency.service.run_ai_consistency_checks",
        lambda profile: [],
    )

    flags = run_consistency_checks(
        db=db,
        resume=make_resume(),
        profile=make_profile(),
    )

    assert flags == []
    assert db.deleted == []
    assert db.added == []
    assert db.flushed is True


def test_dismissed_flags_are_preserved(monkeypatch):
    dismissed_flag = ResumeFlag(
        resume_id=96,
        flag_type=ResumeFlagType.INVALID_DATE_RANGE,
        severity=ResumeFlagSeverity.WARNING,
        title="Dismissed flag",
        description="Recruiter dismissed this flag.",
        evidence=[],
        source=ResumeFlagSource.DETERMINISTIC,
        status=ResumeFlagStatus.DISMISSED,
    )

    db = FakeSession(existing_flags=[dismissed_flag])

    monkeypatch.setattr(
        "app.services.consistency.service.run_deterministic_checks",
        lambda work_experience, education: [],
    )

    monkeypatch.setattr(
        "app.services.consistency.service.run_ai_consistency_checks",
        lambda profile: [],
    )

    flags = run_consistency_checks(
        db=db,
        resume=make_resume(),
        profile=make_profile(),
    )

    assert flags == []
    assert db.deleted == []
    assert db.added == []
    assert db.flushed is True