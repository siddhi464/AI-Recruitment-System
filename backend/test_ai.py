import json
from datetime import datetime
from types import SimpleNamespace
from uuid import uuid4

import pytest

from app.schemas.resume import (
    ResumeProfile,
    IdentityContact,
    ProfessionalProfile,
    Skills,
    ResumeMetadata,
    WorkExperience,

)

from app.services.consistency.ai import (
    _parse_ai_response,
    _build_analysis_payload,
    run_ai_consistency_checks,
)

def make_clean_david_profile() -> ResumeProfile:
    """
    Realistic clean resume profile based on David Miller's resume.
    The employment timeline is internally consistent.
    """

    profile = make_profile()

    profile.professional_profile.total_experience_years = 12
    profile.professional_profile.current_job_title = (
        "Staff Software Engineer"
    )
    profile.professional_profile.professional_summary = (
        "Staff Software Engineer with 12 years of experience."
    )

    profile.work_experience = [
        {
            "company_name": "CloudScale Solutions",
            "job_title": "Staff Software Engineer",
            "start_date": "2021",
            "end_date": None,
            "date_precision": "year",
            "is_current": True,
        },
        {
            "company_name": "Apex Financial Technologies",
            "job_title": "Senior Backend Engineer",
            "start_date": "2017",
            "end_date": "2021",
            "date_precision": "year",
            "is_current": False,
        },
        {
            "company_name": "Vanguard Web Systems",
            "job_title": "Software Engineer",
            "start_date": "2014",
            "end_date": "2017",
            "date_precision": "year",
            "is_current": False,
        },
    ]

    return profile


def make_profile() -> ResumeProfile:
    """
    Minimal valid ResumeProfile used by the tests.
    """

    return ResumeProfile(
        identity=IdentityContact(
            full_name="David Miller",
            email=None,
            phone=None,
            linkedin_url=None,
            github_url=None,
            portfolio_url=None,
        ),
        professional_profile=ProfessionalProfile(
            professional_summary=(
                "Staff Software Engineer with 12 years of experience."
            ),
            current_job_title="Staff Software Engineer",
            total_experience_years=12,
            primary_roles=["Software Engineer"],
            industries=[],
            domains=[],
            career_focus=[],
        ),
        skills=Skills(
            skill_evidence=[],
        ),
        work_experience=[],
        education=[],
        projects=[],
        certifications=[],
        languages=[],
        resume_metadata=ResumeMetadata(
            source_document_id=uuid4(),
            original_filename="test.pdf",
            file_type="pdf",
            file_size=1000,
            upload_timestamp=datetime.now(),
        ),
    )

def make_clean_david_profile() -> ResumeProfile:
    """
    Realistic clean resume profile based on David Miller's resume.
    The employment timeline is internally consistent.
    """

    profile = make_profile()

    profile.professional_profile.total_experience_years = 12
    profile.professional_profile.current_job_title = (
        "Staff Software Engineer"
    )
    profile.professional_profile.professional_summary = (
        "Staff Software Engineer with 12 years of experience."
    )

    profile.work_experience = [
        WorkExperience(
            company="CloudScale Solutions",
            job_title="Staff Software Engineer",
            start_date="2021",
            end_date=None,
            date_precision="year",
            is_current=True,
        ),
        WorkExperience(
            company="Apex Financial Technologies",
            job_title="Senior Backend Engineer",
            start_date="2017",
            end_date="2021",
            date_precision="year",
            is_current=False,
        ),
        WorkExperience(
            company="Vanguard Web Systems",
            job_title="Software Engineer",
            start_date="2014",
            end_date="2017",
            date_precision="year",
            is_current=False,
        ),
    ]

    return profile

def make_inconsistent_experience_profile() -> ResumeProfile:
    """
    Synthetic profile where the claimed total experience
    is substantially higher than what the employment history supports.
    """

    profile = make_profile()

    profile.professional_profile.total_experience_years = 12
    profile.professional_profile.current_job_title = (
        "Senior Software Engineer"
    )
    profile.professional_profile.professional_summary = (
        "Senior Software Engineer with 12 years of experience."
    )

    profile.work_experience = [
        WorkExperience(
            company="TechCorp",
            job_title="Senior Software Engineer",
            start_date="2022",
            end_date=None,
            date_precision="year",
            is_current=True,
        ),
        WorkExperience(
            company="WebWorks",
            job_title="Software Engineer",
            start_date="2020",
            end_date="2022",
            date_precision="year",
            is_current=False,
        ),
    ]

    return profile

# ============================================================
# _parse_ai_response
# ============================================================


def test_parse_valid_ai_response():
    response = json.dumps(
        {
            "flags": [
                {
                    "flag_type": "unsupported_experience_claim",
                    "severity": "warning",
                    "title": "Experience claim needs review",
                    "description": (
                        "The stated total experience is not fully "
                        "supported by the listed employment history."
                    ),
                    "evidence": [
                        {
                            "source": "professional_profile",
                            "detail": "12 years claimed",
                        }
                    ],
                }
            ]
        }
    )

    results = _parse_ai_response(response)

    assert len(results) == 1

    flag = results[0]

    assert flag.flag_type == "unsupported_experience_claim"
    assert flag.severity == "warning"
    assert flag.title == "Experience claim needs review"
    assert len(flag.evidence) == 1
    assert flag.source == "ai"


def test_parse_empty_flags():
    response = json.dumps(
        {
            "flags": []
        }
    )

    results = _parse_ai_response(response)

    assert results == []


def test_parse_invalid_json():
    response = "this is not valid json"

    with pytest.raises(ValueError, match="invalid JSON"):
        _parse_ai_response(response)


def test_parse_unknown_flag_type_is_ignored():
    response = json.dumps(
        {
            "flags": [
                {
                    "flag_type": "fraud_detected",
                    "severity": "warning",
                    "title": "Fraud",
                    "description": "This should not be accepted.",
                    "evidence": [],
                }
            ]
        }
    )

    results = _parse_ai_response(response)

    assert results == []


def test_parse_invalid_severity_is_ignored():
    response = json.dumps(
        {
            "flags": [
                {
                    "flag_type": "unsupported_experience_claim",
                    "severity": "critical",
                    "title": "Invalid severity",
                    "description": "This should not be accepted.",
                    "evidence": [],
                }
            ]
        }
    )

    results = _parse_ai_response(response)

    assert results == []


def test_parse_missing_title_is_ignored():
    response = json.dumps(
        {
            "flags": [
                {
                    "flag_type": "unsupported_experience_claim",
                    "severity": "warning",
                    "description": "Missing title.",
                    "evidence": [],
                }
            ]
        }
    )

    results = _parse_ai_response(response)

    assert results == []


def test_parse_non_list_evidence_becomes_empty_list():
    response = json.dumps(
        {
            "flags": [
                {
                    "flag_type": "unsupported_experience_claim",
                    "severity": "info",
                    "title": "Review experience claim",
                    "description": "Potential inconsistency.",
                    "evidence": "invalid evidence",
                }
            ]
        }
    )

    results = _parse_ai_response(response)

    assert len(results) == 1
    assert results[0].evidence == []


# ============================================================
# _build_analysis_payload
# ============================================================


def test_build_analysis_payload():
    profile = make_profile()

    payload = _build_analysis_payload(profile)

    assert payload["identity"]["name"] == "David Miller"

    assert (
        payload["professional_profile"]["total_experience_years"]
        == 12
    )

    assert (
        payload["professional_profile"]["current_job_title"]
        == "Staff Software Engineer"
    )

    assert payload["work_experience"] == []
    assert payload["education"] == []
    assert payload["projects"] == []
    assert payload["certifications"] == []


# ============================================================
# run_ai_consistency_checks
# ============================================================


def test_run_ai_consistency_checks(monkeypatch):
    profile = make_profile()

    def fake_generate_content(*args, **kwargs):
        return SimpleNamespace(
            text=json.dumps(
                {
                    "flags": [
                        {
                            "flag_type": "unsupported_experience_claim",
                            "severity": "warning",
                            "title": "Experience claim needs review",
                            "description": (
                                "The claimed experience should be reviewed."
                            ),
                            "evidence": [
                                {
                                    "source": "professional_profile",
                                    "detail": "12 years claimed",
                                }
                            ],
                        }
                    ]
                }
            )
        )

    monkeypatch.setattr(
        "app.services.consistency.ai.ai_service.generate_content",
        fake_generate_content,
    )

    results = run_ai_consistency_checks(profile)

    assert len(results) == 1
    assert results[0].flag_type == "unsupported_experience_claim"
    assert results[0].severity == "warning"


def test_run_ai_consistency_checks_with_no_flags(monkeypatch):
    profile = make_profile()

    def fake_generate_content(*args, **kwargs):
        return SimpleNamespace(
            text=json.dumps(
                {
                    "flags": []
                }
            )
        )

    monkeypatch.setattr(
        "app.services.consistency.ai.ai_service.generate_content",
        fake_generate_content,
    )

    results = run_ai_consistency_checks(profile)

    assert results == []

def test_clean_profile_produces_no_ai_flags(monkeypatch):
    profile = make_clean_david_profile()

    def fake_generate_content(*args, **kwargs):
        return SimpleNamespace(
            text=json.dumps(
                {
                    "flags": []
                }
            )
        )

    monkeypatch.setattr(
        "app.services.consistency.ai.ai_service.generate_content",
        fake_generate_content,
    )

    results = run_ai_consistency_checks(profile)

    assert results == []

def test_inconsistent_experience_profile_produces_relevant_flag(
    monkeypatch,
):
    profile = make_inconsistent_experience_profile()

    def fake_generate_content(*args, **kwargs):
        return SimpleNamespace(
            text=json.dumps(
                {
                    "flags": [
                        {
                            "flag_type": "unsupported_experience_claim",
                            "severity": "warning",
                            "title": "Experience claim needs review",
                            "description": (
                                "The claimed total experience is "
                                "not fully supported by the listed "
                                "employment history."
                            ),
                            "evidence": [
                                {
                                    "source": "professional_profile",
                                    "detail": "12 years claimed",
                                },
                                {
                                    "source": "work_experience",
                                    "detail": (
                                        "Listed employment history "
                                        "does not support the claim."
                                    ),
                                },
                            ],
                        }
                    ]
                }
            )
        )

    monkeypatch.setattr(
        "app.services.consistency.ai.ai_service.generate_content",
        fake_generate_content,
    )

    results = run_ai_consistency_checks(profile)

    assert len(results) == 1

    assert (
        results[0].flag_type
        == "unsupported_experience_claim"
    )

    assert results[0].severity == "warning"