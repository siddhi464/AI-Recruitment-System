from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models.candidate import Candidate
from app.models.education import Education
from app.models.professional_profile import ProfessionalProfile
from app.models.skill import Skill
from app.models.skill_evidence import SkillEvidence
from app.schemas.query_understanding import CandidateQuery


class CandidateSearchService:

    # =====================================================
    # Public Search Method
    # =====================================================

    @staticmethod
    def search_candidates(
        db: Session,
        query: CandidateQuery,
    ) -> list[Candidate]:

        candidate_ids: set[int] | None = None

        # -------------------------------------------------
        # Skill filtering
        # -------------------------------------------------

        if query.skills:
            skill_candidate_ids = (
                CandidateSearchService._search_by_skills(
                    db=db,
                    skills=query.skills,
                )
            )

            candidate_ids = skill_candidate_ids

        # -------------------------------------------------
        # Experience filtering
        # -------------------------------------------------

        if (
            query.minimum_experience_years is not None
            or query.maximum_experience_years is not None
        ):
            experience_candidate_ids = (
                CandidateSearchService._search_by_experience(
                    db=db,
                    minimum_years=query.minimum_experience_years,
                    maximum_years=query.maximum_experience_years,
                )
            )

            candidate_ids = (
                experience_candidate_ids
                if candidate_ids is None
                else candidate_ids.intersection(
                    experience_candidate_ids
                )
            )

        # -------------------------------------------------
        # Location filtering
        # -------------------------------------------------

        if query.location:
            location_candidate_ids = (
                CandidateSearchService._search_by_location(
                    db=db,
                    location=query.location,
                )
            )

            candidate_ids = (
                location_candidate_ids
                if candidate_ids is None
                else candidate_ids.intersection(
                    location_candidate_ids
                )
            )

        # -------------------------------------------------
        # Education filtering
        # -------------------------------------------------

        if query.education:
            education_candidate_ids = (
                CandidateSearchService._search_by_education(
                    db=db,
                    education=query.education,
                )
            )

            candidate_ids = (
                education_candidate_ids
                if candidate_ids is None
                else candidate_ids.intersection(
                    education_candidate_ids
                )
            )

        # -------------------------------------------------
        # No deterministic criteria
        # -------------------------------------------------

        if candidate_ids is None:
            return list(
                db.scalars(
                    select(Candidate)
                ).all()
            )

        if not candidate_ids:
            return []

        # -------------------------------------------------
        # Retrieve candidates
        # -------------------------------------------------

        return list(
            db.scalars(
                select(Candidate)
                .where(
                    Candidate.id.in_(candidate_ids)
                )
                .order_by(Candidate.id)
            ).all()
        )

    # =====================================================
    # Skill Search
    # =====================================================

    @staticmethod
    def _search_by_skills(
        db: Session,
        skills,
    ) -> set[int]:

        candidate_ids: set[int] | None = None

        for skill in skills:

            search_name = skill.name.strip().lower()

            rows = db.execute(
                select(
                    SkillEvidence.candidate_id
                )
                .join(
                    Skill,
                    Skill.id == SkillEvidence.skill_id,
                )
                .where(
                    func.lower(
                        Skill.canonical_name
                    ) == search_name
                )
            ).all()

            matched_ids = {
                row[0]
                for row in rows
            }

            if candidate_ids is None:
                candidate_ids = matched_ids
            else:
                candidate_ids = candidate_ids.intersection(
                    matched_ids
                )

            if not candidate_ids:
                return set()

        return candidate_ids or set()

    # =====================================================
    # Experience Search
    # =====================================================

    @staticmethod
    def _search_by_experience(
        db: Session,
        minimum_years: float | None,
        maximum_years: float | None,
    ) -> set[int]:

        statement = select(
            ProfessionalProfile.candidate_id
        )

        if minimum_years is not None:
            statement = statement.where(
                ProfessionalProfile.total_experience_years
                >= minimum_years
            )

        if maximum_years is not None:
            statement = statement.where(
                ProfessionalProfile.total_experience_years
                <= maximum_years
            )

        rows = db.execute(statement).all()

        return {
            row[0]
            for row in rows
        }

    # =====================================================
    # Location Search
    # =====================================================

    @staticmethod
    def _search_by_location(
        db: Session,
        location: str,
    ) -> set[int]:

        search_location = location.strip().lower()

        rows = db.execute(
            select(Candidate.id)
            .where(
                func.lower(
                    Candidate.location
                ).contains(search_location)
            )
        ).all()

        return {
            row[0]
            for row in rows
        }

    # =====================================================
    # Education Search
    # =====================================================

    @staticmethod
    def _search_by_education(
        db: Session,
        education: str,
    ) -> set[int]:

        search_education = education.strip().lower()

        rows = db.execute(
            select(Education.candidate_id)
            .where(
                func.lower(
                    Education.degree
                ).contains(search_education)
                |
                func.lower(
                    Education.field_of_study
                ).contains(search_education)
            )
        ).all()

        return {
            row[0]
            for row in rows
        }
    