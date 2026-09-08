from sqlalchemy import select

from app.database import SessionLocal
from app.models.job import Job
from app.models.candidate import Candidate
from app.models.job_application import JobApplication
from app.services.matching_service import MatchingService


# =========================================================
# CONFIG
# =========================================================

JOB_ID = 1


# =========================================================
# TEST
# =========================================================

def test_job_matching():
    db = SessionLocal()

    try:
        # -------------------------------------------------
        # 1. Get the job
        # -------------------------------------------------
        job = db.get(Job, JOB_ID)

        if not job:
            print(f"Job with ID {JOB_ID} not found.")
            return

        print("=" * 70)
        print("JOB")
        print("=" * 70)
        print(f"ID: {job.id}")
        print(f"Title: {job.title}")
        print(f"Location: {job.location}")
        print(
            f"Experience: "
            f"{job.min_experience_years} - "
            f"{job.max_experience_years} years"
        )

        # -------------------------------------------------
        # 2. Get all applications for this job
        # -------------------------------------------------
        applications = db.scalars(
            select(JobApplication)
            .where(JobApplication.job_id == JOB_ID)
            .order_by(JobApplication.applied_at)
        ).all()

        print()
        print("=" * 70)
        print("APPLICATIONS")
        print("=" * 70)
        print(f"Total applications: {len(applications)}")

        if not applications:
            print("No candidates have applied to this job.")
            return

        # -------------------------------------------------
        # 3. Match every applicant
        # -------------------------------------------------
        matcher = MatchingService()

        results = []

        for application in applications:

            candidate = db.get(
                Candidate,
                application.candidate_id,
            )

            if not candidate:
                print(
                    f"\nSkipping application {application.id}: "
                    f"candidate {application.candidate_id} not found."
                )
                continue

            print()
            print("-" * 70)
            print(f"Candidate: {candidate.full_name}")
            print(f"Candidate ID: {candidate.id}")
            print(f"Application ID: {application.id}")
            print(f"Application status: {application.status}")

            result = matcher.match_candidate_to_job(
                db=db,
                job=job,
                candidate=candidate,
            )

            # -------------------------------------------------
            # Missing embeddings
            # -------------------------------------------------
            if result is None:
                print("MATCHING: Could not be performed.")
                print(
                    "Reason: job or candidate embedding is missing."
                )
                continue

            results.append(result)

            # -------------------------------------------------
            # Semantic similarity
            # -------------------------------------------------
            print(
                f"Semantic similarity: "
                f"{result.semantic_similarity:.4f}"
            )

            # -------------------------------------------------
            # Skills
            # -------------------------------------------------
            print()
            print("Skills:")

            print(
                f"  Required matched: "
                f"{result.skills.matched_count}"
            )

            print(
                f"  Missing required: "
                f"{result.skills.missing_required_count}"
            )

            print(
                f"  Missing preferred: "
                f"{result.skills.missing_preferred_count}"
            )

            if result.skills.required:
                print()
                print("  Required skills:")

                for skill in result.skills.required:
                    status = "MATCH" if skill.matched else "MISSING"

                    print(
                        f"    [{status}] {skill.name}"
                        f" | candidate: "
                        f"{skill.candidate_skill}"
                    )

            if result.skills.preferred:
                print()
                print("  Preferred skills:")

                for skill in result.skills.preferred:
                    status = "MATCH" if skill.matched else "MISSING"

                    print(
                        f"    [{status}] {skill.name}"
                        f" | candidate: "
                        f"{skill.candidate_skill}"
                    )

            # -------------------------------------------------
            # Experience
            # -------------------------------------------------
            print()
            print("Experience:")

            print(
                f"  Candidate: "
                f"{result.experience.candidate_years} years"
            )

            print(
                f"  Required minimum: "
                f"{result.experience.required_minimum_years}"
            )

            print(
                f"  Required maximum: "
                f"{result.experience.required_maximum_years}"
            )

            print(
                f"  Status: "
                f"{result.experience.status}"
            )

            print(
                f"  Meets minimum: "
                f"{result.experience.meets_minimum}"
            )

            print(
                f"  Within range: "
                f"{result.experience.within_required_range}"
            )
            # -------------------------------------------------
            # Education
            # -------------------------------------------------
            print()
            print("Education:")

            print(
                f"  Matched: "
                f"{result.education.matched_count}"
            )

            print(
                f"  Missing required: "
                f"{result.education.missing_required_count}"
            )

            print(
                f"  Unknown required: "
                f"{result.education.unknown_required_count}"
            )

            if result.education.requirements:
                print()

                for education in result.education.requirements:
                    print(
                        f"    [{education.status}] "
                        f"{education.requirement}"
                        f" | candidate degree: "
                        f"{education.candidate_degree}"
                        f" | field: "
                        f"{education.candidate_field_of_study}"
                    )
            # -------------------------------------------------
            # Location
            # -------------------------------------------------
            print()
            print("Location:")

            print(
                f"  Job: "
                f"{result.location.job_location}"
            )

            print(
                f"  Candidate: "
                f"{result.location.candidate_location}"
            )

            print(
                f"  Status: "
                f"{result.location.status}"
            )

            print(
                f"  Match type: "
                f"{result.location.match_type}"
            )

        # =====================================================
        # SUMMARY
        # =====================================================

        print()
        print()
        print("=" * 70)
        print("MATCHING SUMMARY")
        print("=" * 70)

        print(
            f"Applications found: {len(applications)}"
        )

        print(
            f"Candidates successfully matched: {len(results)}"
        )

        print(
            f"Candidates without embeddings: "
            f"{len(applications) - len(results)}"
        )

        # -----------------------------------------------------
        # Display semantic similarity for comparison
        # -----------------------------------------------------

        if results:
            print()
            print("Semantic similarity comparison:")
            print()

            sorted_results = sorted(
                results,
                key=lambda r: (
                    r.semantic_similarity
                    if r.semantic_similarity is not None
                    else -1
                ),
                reverse=True,
            )

            for index, result in enumerate(
                sorted_results,
                start=1,
            ):
                candidate = db.get(
                    Candidate,
                    result.candidate_id,
                )

                print(
                    f"{index}. "
                    f"{candidate.full_name} "
                    f"(ID: {candidate.id}) "
                    f"-> "
                    f"{result.semantic_similarity:.4f}"
                )

        print()
        print("=" * 70)
        print("TEST COMPLETED")
        print("=" * 70)

    finally:
        db.close()


if __name__ == "__main__":
    test_job_matching()