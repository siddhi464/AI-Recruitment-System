from app.services.embedding_service import EmbeddingService


def main():

    print("Loading embedding model...")

    service = EmbeddingService()

    text = """
    Backend Engineer with experience in Python,
    FastAPI, PostgreSQL, REST APIs and Docker.
    """

    print("Generating embedding...")

    embedding = service.generate_embedding(text)

    print("Embedding generated successfully")
    print("Dimension:", len(embedding))
    print("First 10 values:")
    print(embedding[:10])


if __name__ == "__main__":
    main()