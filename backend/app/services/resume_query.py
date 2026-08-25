from sqlalchemy.orm import Session

from app.models.resume import Resume
from app.schemas.resume import (
    ResumeDetailResponse,
    Skills,
    SkillEvidence,
)


def get_resume_by_id(
    db: Session,
    resume_id: int,
) -> Resume | None:
    return db.get(Resume, resume_id)


def build_resume_detail_response(
    resume: Resume,
) -> ResumeDetailResponse:
    candidate = resume.candidate

    skill_evidence_records = candidate.skill_evidence

    technical_skills = []
    tools_and_technologies = []
    soft_skills = []
    domain_skills = []
    skill_evidence = []

    category_mapping = {
        "technical_skills": technical_skills,
        "tools_and_technologies": tools_and_technologies,
        "soft_skills": soft_skills,
        "domain_skills": domain_skills,
    }

    for evidence in skill_evidence_records:
        skill = evidence.skill

        category_list = category_mapping.get(skill.category)

        if category_list is not None:
            category_list.append(skill.canonical_name)

        skill_evidence.append(
            SkillEvidence(
                name=skill.canonical_name,
                normalized_name=skill.canonical_name,
                category=skill.category,
                aliases_detected=evidence.aliases_detected,
                years_of_experience=evidence.years_of_experience,
                last_used=evidence.last_used,
                proficiency=evidence.proficiency,
                evidence_count=evidence.evidence_count,
                explicit=evidence.explicit,
            )
        )

    skills = Skills(
        technical_skills=technical_skills,
        tools_and_technologies=tools_and_technologies,
        soft_skills=soft_skills,
        domain_skills=domain_skills,
        skill_evidence=skill_evidence,
    )

    return ResumeDetailResponse(
        id=resume.id,
        source_document_id=resume.source_document_id,
        candidate_id=resume.candidate_id,
        original_filename=resume.original_filename,
        file_type=resume.file_type,
        file_size=resume.file_size,
        upload_timestamp=resume.upload_timestamp,
        extraction_timestamp=resume.extraction_timestamp,
        extraction_status=resume.extraction_status.value,
        candidate=candidate,
        professional_profile=candidate.professional_profile,
        skills=skills,
        work_experience=candidate.work_experiences,
        education=candidate.education,
        projects=candidate.projects,
        certifications=candidate.certifications,
        languages=candidate.languages,
    )