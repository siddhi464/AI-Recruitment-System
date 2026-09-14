from sqlalchemy import select
from sqlalchemy.orm import Session

from app.config.embedding_config import EMBEDDING_MODEL_NAME
from app.models.candidate import Candidate
from app.repositories.embedding_repository import EmbeddingRepository
from app.services.embedding_service import EmbeddingService
from app.services.matching_service import calculate_cosine_similarity
from app.schemas.matching import CandidateJobMatchResult


class CandidateSemanticSearchService:

    @staticmethod
    def search_candidates(
        db: Session,
        query: str,
    ) -> list[CandidateJobMatchResult]:
        """
        Perform semantic search across all candidates.

        The query is converted into an embedding and compared
        against each candidate's stored resume embedding.

        This method does not reject, shortlist, or make hiring
        decisions. It only calculates semantic similarity.
        """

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
        # Load all candidates
        # -------------------------------------------------

        candidates = list(
            db.scalars(
                select(Candidate)
                .order_by(Candidate.id)
            ).all()
        )

        results: list[CandidateJobMatchResult] = []

        # -------------------------------------------------
        # Compare query against every candidate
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

            # Candidate may not have an embedding yet.
            if not candidate_embedding_record:
                continue

            similarity = calculate_cosine_similarity(
                query_embedding,
                candidate_embedding_record.embedding,
            )

            results.append(
                CandidateJobMatchResult(
                    job_id=None,
                    candidate_id=candidate.id,
                    semantic_similarity=similarity,
                )
            )

        # -------------------------------------------------
        # Highest semantic similarity first
        # -------------------------------------------------

        results.sort(
            key=lambda result: (
                result.semantic_similarity
                if result.semantic_similarity is not None
                else -1.0
            ),
            reverse=True,
        )

        return results