from sqlalchemy.orm import Session

from app.models.candidate import Candidate
from app.models.certification import Certification
from app.models.education import Education
from app.models.language import Language
from app.models.professional_profile import ProfessionalProfile
from app.models.project import Project
from app.models.skill import Skill
from app.models.skill_evidence import SkillEvidence
from app.models.work_experience import WorkExperience

from app.schemas.resume import ResumeProfile

def _apply_resume_identity(
    candidate: Candidate,
    identity,
    *,
    preserve_core_identity: bool,
) -> None:
    if not preserve_core_identity:
        candidate.full_name = identity.full_name
        candidate.email = (
            identity.email.strip().lower()
            if identity.email
            else None
        )
        candidate.phone = identity.phone
        candidate.location = getattr(identity, "location", None)

    candidate.linkedin_url = (
        str(identity.linkedin_url)
        if identity.linkedin_url
        else None
    )
    candidate.github_url = (
        str(identity.github_url)
        if identity.github_url
        else None
    )
    candidate.portfolio_url = (
        str(identity.portfolio_url)
        if identity.portfolio_url
        else None
    )

def persist_resume_profile(
    db: Session,
    profile: ResumeProfile,
    candidate: Candidate,
    preserve_candidate_identity: bool = False,
) -> Candidate:
    """
    Persist a validated ResumeProfile into the relational database.

    Existing extracted profile data for the candidate is replaced so that
    re-processing the same resume does not create duplicate records.
    """

    # ---------------------------------------------------------
    # 1. Candidate / identity
    # ---------------------------------------------------------
    _apply_resume_identity(
        candidate,
        profile.identity,
        preserve_core_identity=preserve_candidate_identity,
    )
    db.flush()

    if not preserve_candidate_identity:
        candidate.full_name = profile.identity.full_name
        candidate.email = (
            profile.identity.email.strip().lower()
            if profile.identity.email
            else None
        )
        candidate.phone = profile.identity.phone
        candidate.location = getattr(profile.identity, "location", None)

    candidate.linkedin_url = (
        str(profile.identity.linkedin_url)
        if profile.identity.linkedin_url
        else None
    )

    candidate.github_url = (
        str(profile.identity.github_url)
        if profile.identity.github_url
        else None
    )

    candidate.portfolio_url = (
        str(profile.identity.portfolio_url)
        if profile.identity.portfolio_url
        else None
    )

    db.flush()

    # ---------------------------------------------------------
    # 2. Remove existing extracted profile data
    # ---------------------------------------------------------

    db.query(SkillEvidence).filter(
        SkillEvidence.candidate_id == candidate.id
    ).delete(synchronize_session=False)

    db.query(ProfessionalProfile).filter(
        ProfessionalProfile.candidate_id == candidate.id
    ).delete(synchronize_session=False)

    db.query(WorkExperience).filter(
        WorkExperience.candidate_id == candidate.id
    ).delete(synchronize_session=False)

    db.query(Education).filter(
        Education.candidate_id == candidate.id
    ).delete(synchronize_session=False)

    db.query(Project).filter(
        Project.candidate_id == candidate.id
    ).delete(synchronize_session=False)

    db.query(Certification).filter(
        Certification.candidate_id == candidate.id
    ).delete(synchronize_session=False)

    db.query(Language).filter(
        Language.candidate_id == candidate.id
    ).delete(synchronize_session=False)

    db.flush()

    # ---------------------------------------------------------
    # 3. Professional profile
    # ---------------------------------------------------------

    professional_profile = ProfessionalProfile(
        candidate_id=candidate.id,
        professional_summary=(
            profile.professional_profile.professional_summary
        ),
        current_job_title=(
            profile.professional_profile.current_job_title
        ),
        seniority_level=(
            profile.professional_profile.seniority_level.value
        ),
        total_experience_years=(
            profile.professional_profile.total_experience_years
        ),
        primary_roles=(
            profile.professional_profile.primary_roles
        ),
        industries=(
            profile.professional_profile.industries
        ),
        domains=(
            profile.professional_profile.domains
        ),
        career_focus=(
            profile.professional_profile.career_focus
        ),
    )

    db.add(professional_profile)

    # ---------------------------------------------------------
    # 4. Work experience
    # ---------------------------------------------------------

    for experience in profile.work_experience:
        work_experience = WorkExperience(
            candidate_id=candidate.id,
            company=experience.company,
            job_title=experience.job_title,
            normalized_job_title=experience.normalized_job_title,
            location=experience.location,
            employment_type=experience.employment_type.value,
            start_date=experience.start_date,
            end_date=experience.end_date,
            date_precision=experience.date_precision.value,
            is_current=experience.is_current,
            description=experience.description,
            responsibilities=experience.responsibilities,
            achievements=experience.achievements,
            skills_used=experience.skills_used,
            technologies=experience.technologies,
            domains=experience.domains,
            seniority_level=experience.seniority_level.value,
        )

        db.add(work_experience)

    # ---------------------------------------------------------
    # 5. Education
    # ---------------------------------------------------------

    for education in profile.education:
        education_record = Education(
            candidate_id=candidate.id,
            institution=education.institution,
            degree=education.degree,
            field_of_study=education.field_of_study,
            start_date=education.start_date,
            end_date=education.end_date,
            grade=education.grade,
        )

        db.add(education_record)

    # ---------------------------------------------------------
    # 6. Projects
    # ---------------------------------------------------------

    for project in profile.projects:
        project_record = Project(
            candidate_id=candidate.id,
            name=project.name,
            description=project.description,
            technologies=project.technologies,
            skills=project.skills,
            domain=project.domain,
            role=project.role,
            start_date=project.start_date,
            end_date=project.end_date,
            outcomes=project.outcomes,
            url=str(project.url) if project.url else None,
            project_type=project.project_type.value,
        )

        db.add(project_record)

    # ---------------------------------------------------------
    # 7. Certifications
    # ---------------------------------------------------------

    for certification in profile.certifications:
        certification_record = Certification(
            candidate_id=candidate.id,
            name=certification.name,
            normalized_name=certification.normalized_name,
            issuing_organization=certification.issuing_organization,
            issue_date=certification.issue_date,
            expiration_date=certification.expiration_date,
            credential_id=certification.credential_id,
            credential_url=(
                str(certification.credential_url)
                if certification.credential_url
                else None
            ),
            status=certification.status.value,
        )

        db.add(certification_record)

    # ---------------------------------------------------------
    # 8. Languages
    # ---------------------------------------------------------

    for language in profile.languages:
        language_record = Language(
            candidate_id=candidate.id,
            language=language.language,
            proficiency=language.proficiency,
        )

        db.add(language_record)

    # ---------------------------------------------------------
    # 9. Skills + skill evidence
    # ---------------------------------------------------------

    skill_categories = {
        "technical_skills": profile.skills.technical_skills,
        "tools_and_technologies": profile.skills.tools_and_technologies,
        "soft_skills": profile.skills.soft_skills,
        "domain_skills": profile.skills.domain_skills,
    }

    evidence_by_name = {
        evidence.normalized_name.lower(): evidence
        for evidence in profile.skills.skill_evidence
    }

    for category, skill_names in skill_categories.items():
        for skill_name in skill_names:

            normalized_name = skill_name.strip().lower()

            if not normalized_name:
                continue

            skill = (
                db.query(Skill)
                .filter(
                    Skill.canonical_name == normalized_name
                )
                .first()
            )

            if skill is None:
                skill = Skill(
                    canonical_name=normalized_name,
                    category=category,
                )

                db.add(skill)
                db.flush()

            evidence = evidence_by_name.get(normalized_name)

            if evidence:
                aliases_detected = evidence.aliases_detected
                years_of_experience = evidence.years_of_experience
                last_used = evidence.last_used
                proficiency = evidence.proficiency
                evidence_count = evidence.evidence_count
                explicit = evidence.explicit
            else:
                aliases_detected = []
                years_of_experience = None
                last_used = None
                proficiency = None
                evidence_count = 0
                explicit = True

            skill_evidence = SkillEvidence(
                candidate_id=candidate.id,
                skill_id=skill.id,
                aliases_detected=aliases_detected,
                years_of_experience=years_of_experience,
                last_used=last_used,
                proficiency=proficiency,
                evidence_count=evidence_count,
                explicit=explicit,
            )

            db.add(skill_evidence)

    # ---------------------------------------------------------
    # 10. Flush changes
    # ---------------------------------------------------------

    db.flush()
    db.refresh(candidate)

    return candidate

