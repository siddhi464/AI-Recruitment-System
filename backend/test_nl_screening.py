from app.database import SessionLocal
from app.services.natural_language_screening_service import (
    NaturalLanguageScreeningService,
)


def run_query(db, query: str):

    print()
    print("=" * 70)
    print(f"QUERY: {query}")
    print("=" * 70)

    candidate_query, results = (
        NaturalLanguageScreeningService.screen(
            db=db,
            query_text=query,
        )
    )

    print()
    print("UNDERSTOOD QUERY")
    print("-" * 70)

    print(f"Intent: {candidate_query.intent}")
    print(f"Skills: {candidate_query.skills}")
    print(
        f"Minimum experience: "
        f"{candidate_query.minimum_experience_years}"
    )
    print(
        f"Maximum experience: "
        f"{candidate_query.maximum_experience_years}"
    )
    print(f"Role: {candidate_query.role}")
    print(f"Location: {candidate_query.location}")
    print(f"Education: {candidate_query.education}")
    print(
        f"Semantic query: "
        f"{candidate_query.semantic_query}"
    )

    print()
    print("RESULTS")
    print("-" * 70)

    print(f"Total results: {len(results)}")

    for index, result in enumerate(results, start=1):

        similarity = result.semantic_similarity

        if similarity is not None:
            similarity_text = f"{similarity:.4f}"
        else:
            similarity_text = "N/A"

        print(
            f"{index}. "
            f"Candidate ID: {result.candidate_id} | "
            f"Similarity: {similarity_text}"
        )

        print(
            f"   Skills matched: "
            f"{result.skills.matched_count}"
        )

        print(
            f"   Missing required skills: "
            f"{result.skills.missing_required_count}"
        )

        print(
            f"   Experience: "
            f"{result.experience.status} "
            f"({result.experience.candidate_years} years)"
        )


def main():

    db = SessionLocal()

    try:

        queries = [
            "Show candidates with Python and Azure skills",

            "Find candidates with more than 3 years of experience",

            "Which candidates are suitable for a Data Analyst role?",

            "Show candidates with Python and Azure skills "
            "and more than 3 years of experience",
        ]

        for query in queries:
            run_query(db, query)

    finally:
        db.close()


if __name__ == "__main__":
    main()