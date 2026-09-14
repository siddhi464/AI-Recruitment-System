from app.database import SessionLocal
from app.services.candidate_semantic_search_service import (
    CandidateSemanticSearchService,
)


def main():
    db = SessionLocal()

    try:
        query = "Data Analyst"

        results = (
            CandidateSemanticSearchService.search_candidates(
                db=db,
                query=query,
            )
        )

        print()
        print("=" * 60)
        print(f"SEMANTIC SEARCH: {query}")
        print("=" * 60)

        for result in results:
            print(
                f"Candidate ID: {result.candidate_id}"
            )

            print(
                f"Similarity: "
                f"{result.semantic_similarity:.4f}"
            )

            print("-" * 60)

    finally:
        db.close()


if __name__ == "__main__":
    main()