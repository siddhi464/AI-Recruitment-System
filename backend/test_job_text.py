from sqlalchemy import select

from app.database import SessionLocal
from app.models.job import Job

from app.services.job_text_builder import (
JobTextBuilder,
)

def main():
    with SessionLocal() as db:

        job = db.scalar(
            select(Job)
            .where(Job.id == 1)
        )

        if not job:
            print("Job #1 not found")
            return

        text = JobTextBuilder.build(job)

        print("=" * 80)
        print("JOB REPRESENTATION")
        print("=" * 80)
        print(text)
        print("=" * 80)


if __name__ == "__main__":
    main()
