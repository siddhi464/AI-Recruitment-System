from sqlalchemy import select
from sqlalchemy.orm import Session

from app.config.embedding_config import EMBEDDING_MODEL_NAME
from app.models.candidate import Candidate
from app.repositories.embedding_repository import EmbeddingRepository
from app.services.embedding_service import EmbeddingService
from app.services.matching_service import calculate_cosine_similarity


class CandidateSemanticSearchService:

    @staticmethod
    def search_candidates(
        db: Session,
        query: str,
    ) -> list[tuple[Candidate, float]]:

        if not query or not query.strip():
            raise ValueError(
                "Semantic search query is empty."
            )

        # -------------------------------------------------
        # Generate query embedding
        # -------------------------------------------------

        embedding_service = EmbeddingService()

        query_embedding = (
            embedding_service.generate_embedding(
                query.strip()
            )
        )

        # -------------------------------------------------
        # Get all candidates
        # -------------------------------------------------

        candidates = list(
            db.scalars(
                select(Candidate)
                .order_by(Candidate.id)
            ).all()
        )

        results: list[tuple[Candidate, float]] = []

        # -------------------------------------------------
        # Calculate similarity
        # -------------------------------------------------

        for candidate in candidates:

            candidate_embedding_record = (
                EmbeddingRepository.get_by_entity(
                    db=db,
                    entity_type="candidate",
                    entity_id=candidate.id,
                    model_name=EMBEDDING_MODEL_NAME,
                )
            )

            if not candidate_embedding_record:
                continue

            similarity = calculate_cosine_similarity(
                query_embedding,
                candidate_embedding_record.embedding,
            )

            results.append(
                (
                    candidate,
                    similarity,
                )
            )

        # -------------------------------------------------
        # Highest semantic similarity first
        # -------------------------------------------------

        results.sort(
            key=lambda item: item[1],
            reverse=True,
        )

        return results