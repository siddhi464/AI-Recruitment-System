from sqlalchemy import select

from app.database import SessionLocal
from app.models.candidate import Candidate
from app.models.job import Job
from app.services.matching_service import (
    MatchingService,
    _calculate_work_experience_years,
)

def main():

    db = SessionLocal()

    try:
        JOB_ID = 1
        CANDIDATE_ID = 5

        job = db.get(Job, JOB_ID)
        candidate = db.get(Candidate, CANDIDATE_ID)

        if not job:
            print(f"Job {JOB_ID} not found.")
            return

        if not candidate:
            print(
                f"Candidate {CANDIDATE_ID} not found.")
            return
        
        # job = db.scalar(
        #     select(Job)
        #     .order_by(Job.id)
        # )

        # candidate = db.scalar(
        #     select(Candidate)
        #     .order_by(Candidate.id)
        # )

        # if not job:
        #     print("No jobs found.")
        #     return

        # if not candidate:
        #     print("No candidates found.")
        #     return

        print("\n" + "=" * 60)
        print("CANDIDATE")
        print("=" * 60)

        print(f"ID: {candidate.id}")
        print(f"Name: {candidate.full_name}")

        # ---------------------------------------------
        # Profile experience
        # ---------------------------------------------

        profile_years = None

        if candidate.professional_profile:
            profile_years = (
                candidate.professional_profile
                .total_experience_years
            )

        print(
            f"Profile total experience: "
            f"{profile_years}"
        )

        # ---------------------------------------------
        # Work history
        # ---------------------------------------------

        print("\nWork experience:")

        for experience in candidate.work_experiences:

            print(
                f"  {experience.job_title} "
                f"at {experience.company}"
            )

            print(
                f"    {experience.start_date} "
                f"→ "
                f"{experience.end_date}"
                + (
                    " (current)"
                    if experience.is_current
                    else ""
                )
            )
        calculated_years = _calculate_work_experience_years(
            candidate
        )

        print(
            f"\nCalculated from work history: "
            f"{calculated_years} years"
        )
        # ---------------------------------------------
        # Run matching
        # ---------------------------------------------

        result = MatchingService.match_candidate_to_job(
            db=db,
            job=job,
            candidate=candidate,
        )

        # ---------------------------------------------
        # Result
        # ---------------------------------------------

        print("\n" + "=" * 60)
        print("MATCHING RESULT")
        print("=" * 60)

        print(f"\nJob: {job.title}")
        print(f"Candidate: {candidate.full_name}")

        print(
            f"\nCandidate experience used: "
            f"{result.experience.candidate_years} years"
        )

        print(
            f"Required minimum: "
            f"{result.experience.required_minimum_years}"
        )

        print(
            f"Required maximum: "
            f"{result.experience.required_maximum_years}"
        )

        print(
            f"Meets minimum: "
            f"{result.experience.meets_minimum}"
        )

        print(
            f"Within range: "
            f"{result.experience.within_required_range}"
        )

        print(
            f"\nSemantic similarity: "
            f"{result.semantic_similarity}"
        )

    finally:
        db.close()


if __name__ == "__main__":
    main()