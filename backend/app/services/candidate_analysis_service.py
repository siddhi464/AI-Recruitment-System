import json

from sqlalchemy.orm import Session

from app.models.candidate import Candidate
from app.models.job import Job
from app.models.resume import Resume, ExtractionStatus
from app.schemas.candidate_analysis import CandidateAnalysis
from app.services.ai_service import generate_content


# =========================================================
# AI Instructions
# =========================================================

CANDIDATE_ANALYSIS_SYSTEM_INSTRUCTION = """
You are an AI assistant supporting a recruiter.

Your task is to analyze a candidate's resume against a provided
screening context such as a job description, job requirements,
or recruiter search criteria.

IMPORTANT RULES:

1. Be factual and evidence-based.
2. Use ONLY information present in the candidate data.
3. Do not invent companies, dates, skills, qualifications,
   responsibilities, achievements, or experience.
4. Do not make hiring, rejection, shortlist, or selection decisions.
5. Do not provide an overall candidate score.
6. Do not describe a candidate as "good", "bad", "best", "poor",
   or otherwise make a hiring recommendation.
7. Strengths must be supported by evidence from the resume.
8. Skill gaps should only identify requirements from the screening
   context that are not sufficiently evidenced in the resume.
9. Lack of evidence is NOT proof that the candidate does not have
   a skill.
10. Experience analysis must distinguish between explicitly stated
    experience and inferred information.
11. Interview questions should be relevant to both the screening
    context and the candidate's actual background.
12. "Why this candidate" must contain factual, evidence-based
    reasons explaining why the candidate matched the screening
    criteria. It must not become a hiring recommendation.
13. Return valid JSON matching the requested schema.

The output is advisory and must be reviewed by a recruiter.
"""


class CandidateAnalysisService:
    """
    Service responsible for generating factual, evidence-based
    candidate analysis using a candidate's stored resume/profile
    and a screening context.
    """

    # =========================================================
    # Candidate Data
    # =========================================================

    @staticmethod
    def build_candidate_data(
        db: Session,
        candidate_id: int,
        resume_id: int | None = None,
    ) -> tuple[dict, Resume]:

        candidate = (
            db.query(Candidate)
            .filter(Candidate.id == candidate_id)
            .first()
        )

        if not candidate:
            raise ValueError(
                f"Candidate with id {candidate_id} was not found."
            )

        # -----------------------------------------------------
        # Select resume
        # -----------------------------------------------------

        if resume_id is not None:
            resume = (
                db.query(Resume)
                .filter(
                    Resume.id == resume_id,
                    Resume.candidate_id == candidate_id,
                    Resume.extraction_status == ExtractionStatus.COMPLETED,
                )
                .first()
            )

            if not resume:
                raise ValueError(
                    f"Completed resume {resume_id} was not found "
                    f"for candidate {candidate_id}."
                )

        else:
            resume = (
                db.query(Resume)
                .filter(
                    Resume.candidate_id == candidate_id,
                    Resume.extraction_status == ExtractionStatus.COMPLETED,
                )
                .order_by(Resume.upload_timestamp.desc())
                .first()
            )

            if not resume:
                raise ValueError(
                    f"No completed resume was found "
                    f"for candidate {candidate_id}."
                )

        # -----------------------------------------------------
        # Professional profile
        # -----------------------------------------------------

        profile = candidate.professional_profile

        professional_profile_data = (
            {
                "professional_summary": profile.professional_summary,
                "current_job_title": profile.current_job_title,
                "seniority_level": profile.seniority_level,
                "total_experience_years": profile.total_experience_years,
                "primary_roles": profile.primary_roles,
                "industries": profile.industries,
                "domains": profile.domains,
                "career_focus": profile.career_focus,
            }
            if profile
            else None
        )

        # -----------------------------------------------------
        # Work experience
        # -----------------------------------------------------

        work_experience_data = [
            {
                "company": experience.company,
                "job_title": experience.job_title,
                "normalized_job_title": experience.normalized_job_title,
                "location": experience.location,
                "employment_type": experience.employment_type,
                "start_date": experience.start_date,
                "end_date": experience.end_date,
                "date_precision": experience.date_precision,
                "is_current": experience.is_current,
                "description": experience.description,
                "responsibilities": experience.responsibilities,
                "achievements": experience.achievements,
                "skills_used": experience.skills_used,
                "technologies": experience.technologies,
                "domains": experience.domains,
                "seniority_level": experience.seniority_level,
            }
            for experience in candidate.work_experiences
        ]

        # -----------------------------------------------------
        # Education
        # -----------------------------------------------------

        education_data = [
            {
                "institution": education.institution,
                "degree": education.degree,
                "field_of_study": education.field_of_study,
                "start_date": education.start_date,
                "end_date": education.end_date,
                "grade": education.grade,
            }
            for education in candidate.education
        ]

        # -----------------------------------------------------
        # Projects
        # -----------------------------------------------------

        projects_data = [
            {
                "name": project.name,
                "description": project.description,
                "technologies": project.technologies,
                "skills": project.skills,
                "domain": project.domain,
                "role": project.role,
                "start_date": project.start_date,
                "end_date": project.end_date,
                "outcomes": project.outcomes,
                "url": project.url,
                "project_type": project.project_type,
            }
            for project in candidate.projects
        ]

        # -----------------------------------------------------
        # Certifications
        # -----------------------------------------------------

        certifications_data = [
            {
                "name": certification.name,
                "issuing_organization": certification.issuing_organization,
                "issue_date": certification.issue_date,
                "credential_id": certification.credential_id,
            }
            for certification in candidate.certifications
        ]

        # -----------------------------------------------------
        # Languages
        # -----------------------------------------------------

        languages_data = [
            {
                "language": language.language,
                "proficiency": language.proficiency,
            }
            for language in candidate.languages
        ]

        # -----------------------------------------------------
        # Skill evidence
        # -----------------------------------------------------

        skill_evidence_data = [
            {
                "skill_id": skill.skill_id,
                "aliases_detected": skill.aliases_detected,
                "years_of_experience": skill.years_of_experience,
                "last_used": skill.last_used,
                "proficiency": skill.proficiency,
                "evidence_count": skill.evidence_count,
                "explicit": skill.explicit,
            }
            for skill in candidate.skill_evidence
        ]

        # -----------------------------------------------------
        # Final candidate payload
        # -----------------------------------------------------

        candidate_data = {
            "candidate_id": candidate.id,
            "full_name": candidate.full_name,
            "professional_profile": professional_profile_data,
            "work_experience": work_experience_data,
            "education": education_data,
            "projects": projects_data,
            "certifications": certifications_data,
            "languages": languages_data,
            "skill_evidence": skill_evidence_data,
            "resume": {
                "resume_id": resume.id,
                "original_filename": resume.original_filename,
                "raw_text": resume.raw_text,
            },
        }

        return candidate_data, resume

    # =========================================================
    # Existing Job → Screening Context
    # =========================================================

    @staticmethod
    def build_job_screening_context(
        db: Session,
        job_id: int,
    ) -> dict:

        job = (
            db.query(Job)
            .filter(Job.id == job_id)
            .first()
        )

        if not job:
            raise ValueError(
                f"Job with id {job_id} was not found."
            )

        skills = [
            {
                "name": skill.name,
                "normalized_name": skill.normalized_name,
                "requirement_type": skill.requirement_type,
                "importance": skill.importance,
            }
            for skill in job.skills
        ]

        requirements = [
            {
                "requirement_type": requirement.requirement_type,
                "content": requirement.content,
                "required": requirement.required,
            }
            for requirement in job.requirements
        ]

        education = [
            {
                "degree": item.degree,
                "field_of_study": item.field_of_study,
                "minimum_level": item.minimum_level,
                "required": item.required,
            }
            for item in job.education
        ]

        return {
            "type": "existing_job",
            "job_id": job.id,
            "job_title": job.title,
            "department": job.department,
            "location": job.location,
            "employment_type": job.employment_type,
            "min_experience_years": job.min_experience_years,
            "max_experience_years": job.max_experience_years,
            "work_authorization": job.work_authorization,
            "number_of_openings": job.number_of_openings,
            "description": job.description,
            "raw_text": job.raw_text,
            "skills": skills,
            "requirements": requirements,
            "education": education,
        }

    # =========================================================
    # Gemini Analysis
    # =========================================================

    @staticmethod
    def generate_analysis(
        candidate_data: dict,
        screening_context: dict,
    ) -> CandidateAnalysis:

        prompt = f"""
Analyze the following candidate against the provided screening context.

CANDIDATE DATA:
{json.dumps(candidate_data, indent=2, default=str)}

SCREENING CONTEXT:
{json.dumps(screening_context, indent=2, default=str)}

Return JSON using exactly this structure:

{{
    "summary": {{
        "summary": "Concise factual summary of the candidate."
    }},
    "match_analysis": {{
        "strengths": [
            "Evidence-based relevant strength"
        ],
        "skill_gaps": [
            "Requirement from the screening context that is not sufficiently evidenced"
        ],
        "experience_analysis": "Factual analysis of relevant experience."
    }},
    "why_candidate": [
        "Evidence-based reason the candidate matched the screening context"
    ],
    "interview_questions": [
        "Relevant interview question"
    ]
}}

Remember:

- Do not invent information.
- Do not make a hiring recommendation.
- Do not provide an overall score.
- Do not claim that missing evidence means the candidate definitely
  lacks a skill.
- Keep all conclusions grounded in the candidate data and screening
  context.
"""

        response = generate_content(
            prompt=prompt,
            system_instruction=CANDIDATE_ANALYSIS_SYSTEM_INSTRUCTION,
            response_mime_type="application/json",
        )

        if not response.text:
            raise ValueError(
                "AI analysis returned an empty response."
            )

        data = json.loads(response.text)

        return CandidateAnalysis.model_validate(data)