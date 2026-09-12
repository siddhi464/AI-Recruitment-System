from sqlalchemy.orm import Session

from app.models.job import Job
from app.models.job_education import JobEducation
from app.models.job_requirement import JobRequirement
from app.models.job_skill import JobSkill
from app.schemas.job import JobCreate
from app.services.embedding_generation_service import EmbeddingGenerationService


def persist_job(
    db: Session,
    job_data: JobCreate,
    *,
    raw_text: str | None = None,
    source_document_id=None,
    status: str = "draft",
) -> Job:
    """
    Persist a complete job and all of its related structured data.

    This function is shared by:
    1. Manual recruiter-created jobs
    2. AI-extracted jobs from uploaded JDs
    """

    job = Job(
        title=job_data.title,
        department=job_data.department,
        location=job_data.location,
        employment_type=(
            job_data.employment_type.value
            if job_data.employment_type
            else None
        ),
        min_experience_years=(
            job_data.experience.minimum_years
        ),
        max_experience_years=(
            job_data.experience.maximum_years
        ),
        salary_min=job_data.salary.minimum,
        salary_max=job_data.salary.maximum,
        salary_currency=job_data.salary.currency,
        work_authorization=job_data.work_authorization,
        number_of_openings=job_data.number_of_openings,
        description=job_data.description,
        raw_text=raw_text,
        source_document_id=source_document_id,
        status=status,
    )

    db.add(job)
    db.flush()

    # -----------------------------------------------------
    # Skills
    # -----------------------------------------------------

    for skill in job_data.skills:
        db.add(
            JobSkill(
                job_id=job.id,
                name=skill.name,
                normalized_name=skill.normalized_name,
                requirement_type=skill.requirement_type.value,
                importance=(
                    skill.importance.value
                    if skill.importance
                    else None
                ),
            )
        )

    # -----------------------------------------------------
    # Education
    # -----------------------------------------------------

    for education in job_data.education:
        db.add(
            JobEducation(
                job_id=job.id,
                degree=education.degree,
                field_of_study=education.field_of_study,
                minimum_level=education.minimum_level,
                required=education.required,
            )
        )

    # -----------------------------------------------------
    # Responsibilities
    # -----------------------------------------------------

    for requirement in job_data.responsibilities:
        db.add(
            JobRequirement(
                job_id=job.id,
                requirement_type="responsibility",
                content=requirement.content,
                required=requirement.required,
            )
        )

    # -----------------------------------------------------
    # Qualifications
    # -----------------------------------------------------

    for requirement in job_data.qualifications:
        db.add(
            JobRequirement(
                job_id=job.id,
                requirement_type="qualification",
                content=requirement.content,
                required=requirement.required,
            )
        )

    # -----------------------------------------------------
    # Benefits
    # -----------------------------------------------------

    for requirement in job_data.benefits:
        db.add(
            JobRequirement(
                job_id=job.id,
                requirement_type="benefit",
                content=requirement.content,
                required=requirement.required,
            )
        )

    db.flush()
    db.refresh(job)

    # Generate the semantic embedding only after the complete
    # structured job data has been persisted in the current transaction.
    embedding_service = EmbeddingGenerationService()

    embedding_service.generate_job_embedding(
        db=db,
        job=job,
    )

    return job