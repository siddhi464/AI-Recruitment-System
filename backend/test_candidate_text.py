from sqlalchemy import select

from app.database import SessionLocal
from app.models.candidate import Candidate

from app.services.candidate_text_builder import (
    CandidateTextBuilder,
)


def main():

    with SessionLocal() as db:

        candidate = db.scalar(
            select(Candidate)
            .where(Candidate.id == 1)
        )

        if not candidate:
            print("Candidate #1 not found")
            return

        text = CandidateTextBuilder.build(candidate)

        print("=" * 80)
        print("CANDIDATE REPRESENTATION")
        print("=" * 80)
        print(text)
        print("=" * 80)


if __name__ == "__main__":
    main()