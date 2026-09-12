import traceback

from app.database import SessionLocal
from app.models.candidate import Candidate
from app.models.job import Job
from app.repositories.embedding_repository import EmbeddingRepository
from app.services.embedding_generation_service import EmbeddingGenerationService
from app.config.embedding_config import EMBEDDING_MODEL_NAME

# import sys
# from pathlib import Path

# # Add the backend directory to Python's import path.
# BACKEND_DIR = Path(__file__).resolve().parent
# sys.path.insert(0, str(BACKEND_DIR))

def main():
    print("=" * 70)
    print("EMBEDDING BACKFILL STARTED")
    print("=" * 70)

    print(f"Embedding model: {EMBEDDING_MODEL_NAME}")
    print()

    db = SessionLocal()

    try:
        print("[1] Database connection established.")
        print()

        print("[2] Loading EmbeddingGenerationService...")
        embedding_service = EmbeddingGenerationService()
        print("[OK] EmbeddingGenerationService loaded.")
        print()

        # ============================================================
        # JOB EMBEDDINGS
        # ============================================================

        print("=" * 70)
        print("JOB EMBEDDINGS")
        print("=" * 70)

        jobs = db.query(Job).all()

        print(f"Found {len(jobs)} jobs.")
        print()

        for job in jobs:
            print("-" * 70)
            print(f"Job ID: {job.id}")
            print(f"Title : {job.title}")

            try:
                print("[INFO] Checking/generating job embedding...")

                result = embedding_service.generate_job_embedding(
                    db=db,
                    job=job,
                )

                print("[OK] Job embedding returned.")
                print(f"[INFO] Embedding record ID: {result.id}")
                print(f"[INFO] Entity type: {result.entity_type}")
                print(f"[INFO] Entity ID: {result.entity_id}")
                print(f"[INFO] Model: {result.model_name}")
                print(f"[INFO] Content hash: {result.content_hash}")

            except Exception as exc:
                print("[ERROR] Job embedding failed.")
                print(f"[ERROR] {type(exc).__name__}: {exc}")
                traceback.print_exc()

        print()

        # ============================================================
        # CANDIDATE EMBEDDINGS
        # ============================================================

        print("=" * 70)
        print("CANDIDATE EMBEDDINGS")
        print("=" * 70)

        candidates = db.query(Candidate).all()

        print(f"Found {len(candidates)} candidates.")
        print()

        for candidate in candidates:
            print("-" * 70)
            print(f"Candidate ID: {candidate.id}")
            print(f"Name        : {candidate.full_name}")
            print(f"Email       : {candidate.email}")

            try:
                print("[INFO] Checking/generating candidate embedding...")

                result = embedding_service.generate_candidate_embedding(
                    db=db,
                    candidate=candidate,
                )

                print("[OK] Candidate embedding returned.")
                print(f"[INFO] Embedding record ID: {result.id}")
                print(f"[INFO] Entity type: {result.entity_type}")
                print(f"[INFO] Entity ID: {result.entity_id}")
                print(f"[INFO] Model: {result.model_name}")
                print(f"[INFO] Content hash: {result.content_hash}")

            except Exception as exc:
                print("[ERROR] Candidate embedding failed.")
                print(f"[ERROR] {type(exc).__name__}: {exc}")
                traceback.print_exc()

        # ============================================================
        # COMMIT
        # ============================================================

        print()
        print("=" * 70)
        print("COMMITTING CHANGES")
        print("=" * 70)

        db.commit()

        print("[OK] Database commit successful.")
        print()

        # ============================================================
        # FINAL VERIFICATION
        # ============================================================

        print("=" * 70)
        print("FINAL EMBEDDING COUNT")
        print("=" * 70)

        total_embeddings = db.query(
            EmbeddingRepository.__annotations__.get(
                "Embedding",
                None
            )
        ).count() if False else None

        # Use a direct query through the repository/model instead.
        from app.models.embedding import Embedding

        total = db.query(Embedding).count()

        jobs_count = (
            db.query(Embedding)
            .filter(Embedding.entity_type == "job")
            .count()
        )

        candidates_count = (
            db.query(Embedding)
            .filter(Embedding.entity_type == "candidate")
            .count()
        )

        print(f"Total embeddings     : {total}")
        print(f"Job embeddings       : {jobs_count}")
        print(f"Candidate embeddings : {candidates_count}")
        print()

        print("=" * 70)
        print("EMBEDDING BACKFILL FINISHED")
        print("=" * 70)

    except Exception as exc:
        print()
        print("=" * 70)
        print("FATAL ERROR")
        print("=" * 70)
        print(f"{type(exc).__name__}: {exc}")
        traceback.print_exc()

        db.rollback()

    finally:
        db.close()
        print()
        print("[INFO] Database connection closed.")


if __name__ == "__main__":
    main()