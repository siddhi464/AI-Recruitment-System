from sqlalchemy.orm import Session

from app.models.candidate import Candidate
from app.models.job import Job

from app.repositories.embedding_repository import (
EmbeddingRepository,
)

from app.services.embedding_service import (
EmbeddingService,
)

from app.services.candidate_text_builder import (
CandidateTextBuilder,
)

from app.services.job_text_builder import (
JobTextBuilder,
)

from app.config.embedding_config import (
EMBEDDING_MODEL_NAME,
)

class EmbeddingGenerationService:
    def __init__(self):

        self.embedding_service = (
            EmbeddingService()
        )

    def generate_candidate_embedding(
        self,
        db: Session,
        candidate: Candidate,
    ):

        content = CandidateTextBuilder.build(
            candidate
        )

        if not content:
            raise ValueError(
                f"Candidate {candidate.id} "
                "has no content to embed"
            )

        content_hash = (
            EmbeddingRepository.generate_content_hash(
                content
            )
        )

        existing = (
            EmbeddingRepository.get_existing(
                db=db,
                entity_type="candidate",
                entity_id=candidate.id,
                model_name=EMBEDDING_MODEL_NAME,
                content_hash=content_hash,
            )
        )

        if existing:
            return existing

        vector = (
            self.embedding_service.generate_embedding(
                content
            )
        )

        return EmbeddingRepository.create(
            db=db,
            entity_type="candidate",
            entity_id=candidate.id,
            embedding=vector,
            model_name=EMBEDDING_MODEL_NAME,
            content_hash=content_hash,
        )

    def generate_job_embedding(
        self,
        db: Session,
        job: Job,
    ):

        content = JobTextBuilder.build(
            job
        )

        if not content:
            raise ValueError(
                f"Job {job.id} "
                "has no content to embed"
            )

        content_hash = (
            EmbeddingRepository.generate_content_hash(
                content
            )
        )

        existing = (
            EmbeddingRepository.get_existing(
                db=db,
                entity_type="job",
                entity_id=job.id,
                model_name=EMBEDDING_MODEL_NAME,
                content_hash=content_hash,
            )
        )

        if existing:
            return existing

        vector = (
            self.embedding_service.generate_embedding(
                content
            )
        )

        return EmbeddingRepository.create(
            db=db,
            entity_type="job",
            entity_id=job.id,
            embedding=vector,
            model_name=EMBEDDING_MODEL_NAME,
            content_hash=content_hash,
        )
