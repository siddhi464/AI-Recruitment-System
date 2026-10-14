import json
from datetime import datetime
from uuid import uuid4

from app.schemas.resume import (
    ResumeProfile,
    IdentityContact,
    ProfessionalProfile,
    Skills,
    ResumeMetadata,
    WorkExperience,
)

from app.services.consistency.ai import run_ai_consistency_checks


def make_clean_profile() -> ResumeProfile:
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
        work_experience=[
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
        ],
        education=[],
        projects=[],
        certifications=[],
        languages=[],
        resume_metadata=ResumeMetadata(
            source_document_id=uuid4(),
            original_filename="david_miller.pdf",
            file_type="pdf",
            file_size=1000,
            upload_timestamp=datetime.now(),
        ),
    )


def make_inconsistent_profile() -> ResumeProfile:
    return ResumeProfile(
        identity=IdentityContact(
            full_name="Test Candidate",
            email=None,
            phone=None,
            linkedin_url=None,
            github_url=None,
            portfolio_url=None,
        ),
        professional_profile=ProfessionalProfile(
            professional_summary=(
                "Senior Software Engineer with 12 years of experience."
            ),
            current_job_title="Senior Software Engineer",
            total_experience_years=12,
            primary_roles=["Software Engineer"],
            industries=[],
            domains=[],
            career_focus=[],
        ),
        skills=Skills(
            skill_evidence=[],
        ),
        work_experience=[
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
        ],
        education=[],
        projects=[],
        certifications=[],
        languages=[],
        resume_metadata=ResumeMetadata(
            source_document_id=uuid4(),
            original_filename="test_candidate.pdf",
            file_type="pdf",
            file_size=1000,
            upload_timestamp=datetime.now(),
        ),
    )


def print_results(label, results):
    print("\n" + "=" * 70)
    print(label)
    print("=" * 70)

    if not results:
        print("NO FLAGS")
        return

    for index, flag in enumerate(results, start=1):
        print(f"\nFlag #{index}")
        print(f"Type: {flag.flag_type}")
        print(f"Severity: {flag.severity}")
        print(f"Title: {flag.title}")
        print(f"Description: {flag.description}")
        print(f"Evidence: {json.dumps(flag.evidence, indent=2)}")


if __name__ == "__main__":
    print("Running REAL Gemini AI consistency checks...")

    clean_results = run_ai_consistency_checks(
        make_clean_profile()
    )

    print_results(
        "CLEAN PROFILE",
        clean_results,
    )

    inconsistent_results = run_ai_consistency_checks(
        make_inconsistent_profile()
    )

    print_results(
        "INCONSISTENT PROFILE",
        inconsistent_results,
    )

    print("\nFinished.")