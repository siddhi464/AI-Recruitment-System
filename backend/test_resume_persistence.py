from uuid import UUID

from app.database import SessionLocal
from app.models.candidate import Candidate
from app.schemas.resume import (
    IdentityContact,
    ProfessionalProfile as ProfessionalProfileSchema,
    ResumeMetadata,
    ResumeProfile,
    Skills,
)
from app.services.resume_persistence import persist_resume_profile


profile = ResumeProfile(
    identity=IdentityContact(
        full_name="Persistence Test User",
        email="persistence@example.com",
        phone=None,
        location="Pune, India",
        linkedin_url=None,
        github_url=None,
        portfolio_url=None,
    ),
    professional_profile=ProfessionalProfileSchema(
        professional_summary="Backend developer with Python experience.",
        current_job_title="Software Engineer",
        primary_roles=["Software Engineer"],
        domains=["Backend Development"],
        career_focus=["Software Engineering"],
    ),
    skills=Skills(
        technical_skills=["Python"],
        tools_and_technologies=["FastAPI", "PostgreSQL"],
        soft_skills=[],
        domain_skills=["Backend Development"],
        skill_evidence=[],
    ),
    work_experience=[],
    education=[],
    projects=[],
    certifications=[],
    languages=[],
    resume_metadata=ResumeMetadata(
        source_document_id=UUID(
            "00000000-0000-0000-0000-000000000001"
        ),
        original_filename="test.pdf",
        file_type="pdf",
        file_size=1000,
        upload_timestamp="2026-08-20T00:00:00Z",
        extraction_timestamp=None,
    ),
)


with SessionLocal() as db:
    candidate = Candidate(
        full_name="Existing Candidate",
        email="existing@example.com",
    )

    db.add(candidate)
    db.flush()

    candidate = persist_resume_profile(
        db=db,
        profile=profile,
        candidate=candidate,
    )

    print("=" * 80)
    print("Candidate updated successfully")
    print("Candidate ID:", candidate.id)
    print("Name:", candidate.full_name)
    print("Email:", candidate.email)
    print("Location:", candidate.location)
    print("=" * 80)