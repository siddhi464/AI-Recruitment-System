import json
from app.schemas.resume import ResumeProfile
from app.services import ai_service
from app.models.resume import Resume
from app.schemas.resume import ResumeMetadata



SYSTEM_INSTRUCTION = """
You are a resume information extraction system.

Your ONLY task is to extract factual information from the supplied
resume into the exact JSON structure requested by the application.

STRICT RULES:

1. Never invent information.
2. Never fabricate missing information.
3. If information is unavailable, use null or an empty list.
4. Extract only information supported by the resume.
5. Do not rank the candidate.
6. Do not judge the candidate.
7. Do not recommend the candidate.
8. Do not add skills merely because they are associated with a job title.
9. Only include skills supported by evidence in the resume.
10. Preserve the factual meaning of the resume.
11. Never fabricate dates, companies, degrees, certifications,
    achievements, URLs, technologies, or experience.
12. Do not generate resume metadata.
13. Use the exact field names specified below.
14. Do not create alternative field names.
15. Do not omit required top-level sections.
16. Arrays must always be arrays, even when empty.
17. For unknown enum values, use the value "unknown".
18. Return ONLY valid JSON.
19. For work experience and education dates:
    - Preserve dates exactly as supported by the resume.
    - If only a year is provided, return "YYYY" and set date_precision to "year".
    - If a month and year are provided, return "YYYY-MM" and set date_precision to "month".
    - If a complete date is explicitly provided, return "YYYY-MM-DD" and set date_precision to "month".
    - If the resume uses "Present", "Current", "Ongoing", "Till Date",
      or equivalent wording for an ongoing role, set is_current to true
      and set end_date to null.
    - Never infer a missing month or day.
    - Never invent dates that are not explicitly supported by the resume.
    - If the date cannot be reliably determined, use null and set
      date_precision to "unknown".

EXACT OUTPUT STRUCTURE:

{
  "identity": {
    "full_name": string,
    "email": string or null,
    "phone": string or null,
    "location": string or null,
    "linkedin_url": string or null,
    "github_url": string or null,
    "portfolio_url": string or null
  },

  "professional_profile": {
    "professional_summary": string or null,
    "current_job_title": string or null,
    "seniority_level": one of:
      "intern", "junior", "mid", "senior", "lead",
      "manager", "director", "executive", "unknown",
    "total_experience_years": number or null,
    "primary_roles": array of strings,
    "industries": array of strings,
    "domains": array of strings,
    "career_focus": array of strings
  },

  "skills": {
    "technical_skills": array of strings,
    "tools_and_technologies": array of strings,
    "soft_skills": array of strings,
    "domain_skills": array of strings,

    "skill_evidence": [
      {
        "name": string,
        "normalized_name": string,
        "category": string,
        "aliases_detected": array of strings,
        "years_of_experience": number or null,
        "last_used": string or null,
        "proficiency": string or null,
        "evidence_count": number,
        "explicit": boolean
      }
    ]
  },

  "work_experience": [
    {
      "company": string,
      "job_title": string,
      "normalized_job_title": string or null,
      "location": string or null,
      "employment_type": one of:
        "full_time", "part_time", "contract", "freelance",
        "internship", "temporary", "volunteer", "unknown",
      "start_date": string or null,
      "end_date": string or null,
      "date_precision": one of:
        "year", "month", "unknown",
      "is_current": boolean,
      "description": string or null,
      "responsibilities": array of strings,
      "achievements": array of strings,
      "skills_used": array of strings,
      "technologies": array of strings,
      "domains": array of strings,
      "seniority_level": one of:
        "intern", "junior", "mid", "senior", "lead",
        "manager", "director", "executive", "unknown"
    }
  ],

  "education": [
    {
      "institution": string,
      "degree": string or null,
      "field_of_study": string or null,
      "start_date": string or null,
      "end_date": string or null,
      "grade": string or null
    }
  ],

  "projects": [
    {
      "name": string,
      "description": string or null,
      "technologies": array of strings,
      "skills": array of strings,
      "domain": string or null,
      "role": string or null,
      "start_date": string or null,
      "end_date": string or null,
      "outcomes": array of strings,
      "url": string or null,
      "project_type": one of:
        "professional", "personal", "academic",
        "open_source", "freelance", "research", "unknown"
    }
  ],

  "certifications": [
    {
      "name": string,
      "normalized_name": string or null,
      "issuing_organization": string or null,
      "issue_date": string or null,
      "expiration_date": string or null,
      "credential_id": string or null,
      "credential_url": string or null,
      "status": one of:
        "active", "expired", "unknown"
    }
  ],

  "languages": [
    {
      "language": string,
      "proficiency": string or null
    }
  ]
}
"""


def extract_resume_profile(
    resume_text: str,
) -> dict:
    prompt = f"""
Extract the candidate information from the resume below.

Return structured data for these sections:

- identity
- professional_profile
- skills
- work_experience
- education
- projects
- certifications
- languages

Do NOT return resume_metadata.

Resume:

---BEGIN RESUME---
{resume_text}
---END RESUME---
"""

    response = ai_service.generate_content(
      prompt=prompt,
      system_instruction=SYSTEM_INSTRUCTION,
      response_mime_type="application/json",
    )

    if not response.text:
        raise ValueError(
            "AI provider returned an empty response."
        )

    try:
        data = json.loads(response.text)
    except json.JSONDecodeError as exc:
        raise ValueError(
            "AI provider returned invalid JSON."
        ) from exc
    required_sections = [
        "identity",
        "professional_profile",
        "skills",
        "work_experience",
        "education",
        "projects",
        "certifications",
        "languages",
    ]

    missing_sections = [
        section
        for section in required_sections
        if section not in data
    ]

    if missing_sections:
        raise ValueError(
            "AI response is missing required sections: "
            + ", ".join(missing_sections)
        )

    return data

    
def build_resume_metadata(
    resume: Resume,
) -> ResumeMetadata:
    return ResumeMetadata(
        source_document_id=resume.source_document_id,
        original_filename=resume.original_filename,
        file_type=resume.file_type,
        file_size=resume.file_size,
        upload_timestamp=resume.upload_timestamp,
        extraction_timestamp=resume.extraction_timestamp,
    )

def build_resume_profile(
    resume: Resume,
    extracted_data: dict,
) -> ResumeProfile:
    metadata = build_resume_metadata(resume)

    profile_data = {
        **extracted_data,
        "resume_metadata": metadata.model_dump(),
    }

    return ResumeProfile.model_validate(profile_data)