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
)

from app.services.consistency.ai import (
    _parse_ai_response,
    _build_analysis_payload,
    run_ai_consistency_checks,
)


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