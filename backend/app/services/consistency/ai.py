import json
from dataclasses import dataclass
from typing import Any

from app.services import ai_service
from app.schemas.resume import ResumeProfile


@dataclass
class AIFlagResult:
    flag_type: str
    severity: str
    title: str
    description: str
    evidence: list[dict[str, Any]]
    source: str = "ai"


SYSTEM_INSTRUCTION = """
You are a resume consistency analysis system.

Your ONLY task is to identify potential factual inconsistencies or
unsupported claims within a resume profile.

You are NOT a hiring decision system.

STRICT RULES:

1. Do not rank the candidate.
2. Do not recommend or reject the candidate.
3. Do not assess whether the candidate is suitable for a job.
4. Do not determine whether a candidate is lying or committing fraud.
5. Do not make assumptions about missing information.
6. Do not treat missing information as an inconsistency.
7. Only flag issues that have meaningful evidence.
8. Be conservative.
9. Avoid false positives.
10. Do not duplicate obvious deterministic date checks unless the
    inconsistency requires interpretation of the resume content.
11. Every flag must contain concrete evidence from the supplied data.
12. If there are no meaningful inconsistencies, return an empty list.
13. Return ONLY valid JSON.

Potential inconsistency categories:

- unsupported_experience_claim
- seniority_progression
- employment_claim_inconsistency
- education_work_claim_inconsistency
- skill_experience_inconsistency
- summary_history_inconsistency

Severity must be either:

- info
- warning

Use "warning" only when there is reasonably strong evidence of
a meaningful inconsistency.

Use "info" when something deserves recruiter review but could easily
have a legitimate explanation.

Expected JSON structure:

{
    "flags": [
        {
            "flag_type": "...",
            "severity": "...",
            "title": "...",
            "description": "...",
            "evidence": [
                {
                    "source": "...",
                    "detail": "..."
                }
            ]
        }
    ]
}
"""


def _build_analysis_payload(profile: ResumeProfile) -> dict:
    """
    Build a compact representation of the resume profile for the AI.

    We intentionally send only information relevant to consistency
    analysis.
    """

    return {
        "identity": {
            "name": profile.identity.full_name,
        },
        "professional_profile": {
            "professional_summary": (
                profile.professional_profile.professional_summary
            ),
            "current_job_title": (
                profile.professional_profile.current_job_title
            ),
            "seniority_level": (
                profile.professional_profile.seniority_level.value
                if hasattr(
                    profile.professional_profile.seniority_level,
                    "value",
                )
                else profile.professional_profile.seniority_level
            ),
            "total_experience_years": (
                profile.professional_profile.total_experience_years
            ),
            "primary_roles": profile.professional_profile.primary_roles,
            "industries": profile.professional_profile.industries,
            "domains": profile.professional_profile.domains,
            "career_focus": profile.professional_profile.career_focus,
        },
        "skills": [
            {
                "name": skill.name,
                "normalized_name": skill.normalized_name,
                "years_of_experience": skill.years_of_experience,
                "last_used": skill.last_used,
                "proficiency": skill.proficiency,
                "evidence_count": skill.evidence_count,
                "explicit": skill.explicit,
            }
            for skill in profile.skills.skill_evidence
        ],
        "work_experience": [
            {
                "company": work.company,
                "job_title": work.job_title,
                "start_date": work.start_date,
                "end_date": work.end_date,
                "is_current": work.is_current,
                "employment_type": (
                    work.employment_type.value
                    if hasattr(work.employment_type, "value")
                    else work.employment_type
                ),
                "seniority_level": (
                    work.seniority_level.value
                    if hasattr(work.seniority_level, "value")
                    else work.seniority_level
                ),
                "description": work.description,
                "responsibilities": work.responsibilities,
                "achievements": work.achievements,
                "skills_used": work.skills_used,
                "technologies": work.technologies,
                "domains": work.domains,
            }
            for work in profile.work_experience
        ],
        "education": [
            {
                "institution": education.institution,
                "degree": education.degree,
                "field_of_study": education.field_of_study,
                "start_date": education.start_date,
                "end_date": education.end_date,
                "grade": education.grade,
            }
            for education in profile.education
        ],
        "projects": [
            {
                "name": project.name,
                "description": project.description,
                "technologies": project.technologies,
                "skills": project.skills,
            }
            for project in profile.projects
        ],
        "certifications": [
            {
                "name": certification.name,
                "issue_date": certification.issue_date,
            }
            for certification in profile.certifications
        ],
    }


def _parse_ai_response(response: str) -> list[AIFlagResult]:
    """
    Parse and validate the model's JSON response.
    """

    try:
        data = json.loads(response)
    except json.JSONDecodeError:
        raise ValueError("AI consistency checker returned invalid JSON")

    if not isinstance(data, dict):
        raise ValueError("AI consistency response must be a JSON object")

    flags = data.get("flags", [])

    if not isinstance(flags, list):
        raise ValueError("AI consistency 'flags' must be a list")

    results: list[AIFlagResult] = []

    allowed_types = {
        "unsupported_experience_claim",
        "seniority_progression",
        "employment_claim_inconsistency",
        "education_work_claim_inconsistency",
        "skill_experience_inconsistency",
        "summary_history_inconsistency",
    }

    allowed_severities = {"info", "warning"}

    for flag in flags:
        if not isinstance(flag, dict):
            continue

        flag_type = flag.get("flag_type")
        severity = flag.get("severity")
        title = flag.get("title")
        description = flag.get("description")
        evidence = flag.get("evidence", [])

        if flag_type not in allowed_types:
            continue

        if severity not in allowed_severities:
            continue

        if not title or not description:
            continue

        if not isinstance(evidence, list):
            evidence = []

        results.append(
            AIFlagResult(
                flag_type=flag_type,
                severity=severity,
                title=title,
                description=description,
                evidence=evidence,
            )
        )

    return results


def run_ai_consistency_checks(
    profile: ResumeProfile,
) -> list[AIFlagResult]:
    """
    Run AI-assisted consistency checks against a ResumeProfile.

    This function performs no database writes.
    """

    payload = _build_analysis_payload(profile)

    prompt = f"""
Analyze the following resume profile for potential factual
inconsistencies or unsupported claims.

Remember:

- Missing information is NOT an inconsistency.
- Do not assume information that is not present.
- Be conservative.
- Only report meaningful issues supported by evidence.
- Do not make hiring recommendations.

RESUME PROFILE:

{json.dumps(payload, indent=2, default=str)}

Return ONLY the requested JSON structure.
"""

    response = ai_service.generate_content(
        prompt=prompt,
        system_instruction=SYSTEM_INSTRUCTION,
    )

    if not response.text:
        raise ValueError("AI consistency checker returned an empty response")

    return _parse_ai_response(response.text)