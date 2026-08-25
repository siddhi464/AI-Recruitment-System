from app.schemas.resume import ResumeProfile
from app.services.resume_ai_service import extract_resume_profile


sample_resume = """
Jane Doe
Software Engineer
Pune, India

Email: jane@example.com

EXPERIENCE

Software Engineer
ABC Technologies
2023 - Present

Developed backend services using Python and FastAPI.
Worked with PostgreSQL and Docker.

EDUCATION

Bachelor of Technology in Computer Science
XYZ University
2019 - 2023

PROJECTS

Recruitment Screening System
Built a resume processing application using Python,
FastAPI, PostgreSQL, and machine learning.
"""


result = extract_resume_profile(sample_resume)

profile = ResumeProfile.model_validate({
    **result,
    "resume_metadata": {
        "source_document_id": "00000000-0000-0000-0000-000000000000",
        "original_filename": "test.pdf",
        "file_type": "pdf",
        "file_size": 12345,
        "upload_timestamp": "2026-08-20T00:00:00Z",
        "extraction_timestamp": None,
    },
})

print("=" * 80)
print(profile.model_dump_json(indent=2))
print("=" * 80)

print("Pydantic validation: SUCCESS")