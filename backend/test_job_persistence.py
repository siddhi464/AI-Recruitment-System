from app.database import SessionLocal
from app.schemas.job import JobCreate


def main():
    db = SessionLocal()

    try:
        job_data = JobCreate(
            title="Backend Engineer",
            department="Engineering",
            location="Pune",
            employment_type="full_time",
            experience={
                "minimum_years": 2,
                "maximum_years": 5,
            },
            salary={
                "minimum": 800000,
                "maximum": 1400000,
                "currency": "INR",
            },
            work_authorization="India",
            number_of_openings=2,
            description=(
                "Build and maintain backend services "
                "and REST APIs."
            ),
            skills=[
                {
                    "name": "Python",
                    "normalized_name": "python",
                    "requirement_type": "required",
                    "importance": "high",
                },
                {
                    "name": "FastAPI",
                    "normalized_name": "fastapi",
                    "requirement_type": "required",
                    "importance": "high",
                },
                {
                    "name": "Docker",
                    "normalized_name": "docker",
                    "requirement_type": "preferred",
                    "importance": "medium",
                },
            ],
            education=[
                {
                    "degree": "B.Tech",
                    "field_of_study": "Computer Science",
                    "minimum_level": "bachelor",
                    "required": True,
                }
            ],
            responsibilities=[
                {
                    "content": "Develop and maintain REST APIs.",
                    "required": True,
                },
                {
                    "content": "Collaborate with frontend engineers.",
                    "required": True,
                },
            ],
            qualifications=[
                {
                    "content": "2+ years of backend development experience.",
                    "required": True,
                }
            ],
            benefits=[
                {
                    "content": "Flexible working hours.",
                    "required": False,
                }
            ],
        )

        from app.services.job_persistence import persist_job

        job = persist_job(
            db,
            job_data,
        )

        print("Job persisted successfully")
        print("Job ID:", job.id)
        print("Title:", job.title)

    finally:
        db.close()


if __name__ == "__main__":
    main()