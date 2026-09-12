import hashlib

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.embedding import Embedding


class EmbeddingRepository:

    # =====================================================
    # Content Hash
    # =====================================================

    @staticmethod
    def generate_content_hash(
        content: str,
    ) -> str:

        return hashlib.sha256(
            content.encode("utf-8")
        ).hexdigest()

    # =====================================================
    # Get Existing Embedding by Content
    # =====================================================

    @staticmethod
    def get_existing(
        db: Session,
        entity_type: str,
        entity_id: int,
        model_name: str,
        content_hash: str,
    ) -> Embedding | None:

        return db.scalar(
            select(Embedding)
            .where(
                Embedding.entity_type == entity_type,
                Embedding.entity_id == entity_id,
                Embedding.model_name == model_name,
                Embedding.content_hash == content_hash,
            )
        )

    # =====================================================
    # Get Current Embedding for Entity
    # =====================================================

    @staticmethod
    def get_by_entity(
        db: Session,
        entity_type: str,
        entity_id: int,
        model_name: str,
    ) -> Embedding | None:

        return db.scalar(
            select(Embedding)
            .where(
                Embedding.entity_type == entity_type,
                Embedding.entity_id == entity_id,
                Embedding.model_name == model_name,
            )
            .order_by(
                Embedding.created_at.desc()
            )
        )

    # =====================================================
    # Create Embedding
    # =====================================================

    @staticmethod
    def create(
        db: Session,
        entity_type: str,
        entity_id: int,
        embedding: list[float],
        model_name: str,
        content_hash: str,
    ) -> Embedding:

        record = Embedding(
            entity_type=entity_type,
            entity_id=entity_id,
            embedding=embedding,
            model_name=model_name,
            content_hash=content_hash,
        )

        db.add(record)

        db.flush()

        return record

    # =====================================================
    # Update Existing Embedding
    # =====================================================

    @staticmethod
    def update(
        db: Session,
        record: Embedding,
        embedding: list[float],
        content_hash: str,
    ) -> Embedding:
        """
        Replace the stored vector and content hash for an
        existing entity embedding.
        """

        record.embedding = embedding
        record.content_hash = content_hash

        db.flush()

        return record