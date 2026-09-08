from sentence_transformers import SentenceTransformer

from app.config.embedding_config import (
    EMBEDDING_MODEL_NAME,
    EMBEDDING_DIMENSION,
)


class EmbeddingService:

    def __init__(self):
        self.model = SentenceTransformer(
            EMBEDDING_MODEL_NAME
        )

    def generate_embedding(
        self,
        text: str,
    ) -> list[float]:

        if not text or not text.strip():
            raise ValueError(
                "Cannot generate embedding from empty text"
            )

        embedding = self.model.encode(
            text,
            normalize_embeddings=True,
        )

        result = embedding.tolist()

        self._validate_dimension(result)

        return result

    def generate_embeddings(
        self,
        texts: list[str],
    ) -> list[list[float]]:

        if not texts:
            return []

        cleaned_texts = [
            text.strip()
            for text in texts
            if text and text.strip()
        ]

        if not cleaned_texts:
            raise ValueError(
                "Cannot generate embeddings from empty texts"
            )

        embeddings = self.model.encode(
            cleaned_texts,
            normalize_embeddings=True,
        )

        results = [
            embedding.tolist()
            for embedding in embeddings
        ]

        for result in results:
            self._validate_dimension(result)

        return results

    @staticmethod
    def _validate_dimension(
        embedding: list[float],
    ) -> None:

        if len(embedding) != EMBEDDING_DIMENSION:
            raise ValueError(
                f"Expected embedding dimension "
                f"{EMBEDDING_DIMENSION}, "
                f"got {len(embedding)}"
            )