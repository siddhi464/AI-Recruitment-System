from app.database import SessionLocal
from app.models.job import Job
from app.models.job_document import JobDocument
from app.models.job_skill import JobSkill
from app.models.job_education import JobEducation
from app.models.job_requirement import JobRequirement


def main():
    db = SessionLocal()

    try:
        print("\n========== JOB DOCUMENTS ==========")

        documents = (
            db.query(JobDocument)
            .order_by(JobDocument.created_at)
            .all()
        )

        for document in documents:
            print(
                f"ID: {document.id}"
            )
            print(
                f"  File: {document.original_filename}"
            )
            print(
                f"  Type: {document.file_type}"
            )
            print(
                f"  Size: {document.file_size}"
            )
            print(
                f"  Path: {document.storage_path}"
            )
            print()

        print("\n========== JOBS ==========")

        jobs = (
            db.query(Job)
            .order_by(Job.id)
            .all()
        )

        for job in jobs:
            print(f"ID: {job.id}")
            print(f"  Title: {job.title}")
            print(f"  Department: {job.department}")
            print(f"  Location: {job.location}")
            print(f"  Employment Type: {job.employment_type}")
            print(
                f"  Experience: "
                f"{job.min_experience_years} - "
                f"{job.max_experience_years}"
            )
            print(
                f"  Salary: "
                f"{job.salary_min} - "
                f"{job.salary_max} "
                f"{job.salary_currency}"
            )
            print(
                f"  Openings: {job.number_of_openings}"
            )
            print(
                f"  Source Document: "
                f"{job.source_document_id}"
            )
            print(
                f"  Raw Text Length: "
                f"{len(job.raw_text) if job.raw_text else 0}"
            )
            print(f"  Status: {job.status}")

            skills = (
                db.query(JobSkill)
                .filter(JobSkill.job_id == job.id)
                .all()
            )

            print("  Skills:")
            for skill in skills:
                print(
                    f"    - {skill.name} "
                    f"({skill.requirement_type}, "
                    f"{skill.importance})"
                )

            education = (
                db.query(JobEducation)
                .filter(JobEducation.job_id == job.id)
                .all()
            )

            print("  Education:")
            for item in education:
                print(
                    f"    - {item.degree} | "
                    f"{item.field_of_study} | "
                    f"{item.minimum_level} | "
                    f"required={item.required}"
                )

            requirements = (
                db.query(JobRequirement)
                .filter(JobRequirement.job_id == job.id)
                .all()
            )

            print("  Requirements:")

            for requirement in requirements:
                print(
                    f"    - "
                    f"[{requirement.requirement_type}] "
                    f"{requirement.content} "
                    f"(required={requirement.required})"
                )

            print()
            print("-" * 60)

    finally:
        db.close()


if __name__ == "__main__":
    main()