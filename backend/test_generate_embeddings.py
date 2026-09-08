from sqlalchemy import select

from app.database import SessionLocal

from app.models.candidate import Candidate

from app.services.embedding_generation_service import (
EmbeddingGenerationService,
)

def main():

    with SessionLocal() as db:

        candidates = db.scalars(
            select(Candidate)
            .order_by(Candidate.id)
        ).all()

        if not candidates:
            print("No candidates found.")
            return

        print(
            f"Found {len(candidates)} candidates."
        )

        print(
            "Initializing embedding service..."
        )

        service = EmbeddingGenerationService()

        print()

        for candidate in candidates:

            print(
                f"Generating embedding for "
                f"Candidate #{candidate.id}: "
                f"{candidate.full_name}"
            )

            try:

                embedding = (
                    service.generate_candidate_embedding(
                        db,
                        candidate,
                    )
                )

                print(
                    f"Embedding ID: {embedding.id}"
                )

                print(
                    f"Vector dimension: "
                    f"{len(embedding.embedding)}"
                )

            except Exception as e:

                print(
                    f"FAILED: {e}"
                )

            print()

        db.commit()

        print("=" * 60)
        print(
            "CANDIDATE EMBEDDINGS GENERATED"
        )
        print("=" * 60)


if __name__ == "__main__":
    main()
