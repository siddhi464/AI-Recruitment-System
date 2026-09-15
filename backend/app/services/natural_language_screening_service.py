from sqlalchemy.orm import Session

from app.schemas.job import (
    JobCreate,
    JobEducation,
    JobRequirement,
    JobSkill,
    JobSkillImportance,
    JobSkillRequirementType,
)
from app.schemas.matching import CandidateJobMatchResult
from app.schemas.query_understanding import (
    CandidateQuery,
    QueryIntent,
)
from app.services.candidate_search_service import (
    CandidateSearchService,
)
from app.services.embedding_service import EmbeddingService
from app.services.matching_service import MatchingService
from app.services.query_understanding_service import (
    understand_candidate_query,
)


class NaturalLanguageScreeningService:

    @staticmethod
    def screen(
        db: Session,
        query_text: str,
    ) -> tuple[
        CandidateQuery,
        list[CandidateJobMatchResult],
    ]:

        if not query_text or not query_text.strip():
            raise ValueError(
                "Candidate search query is empty."
            )

        # ---------------------------------------------------------
        # STEP 1: Understand the natural-language query
        # ---------------------------------------------------------

        candidate_query = (
            understand_candidate_query(
                query_text
            )
        )

        # ---------------------------------------------------------
        # STEP 2: Pure semantic search
        # ---------------------------------------------------------

        if (
            candidate_query.intent
            == QueryIntent.SEMANTIC_SEARCH
        ):
            results = (
                NaturalLanguageScreeningService
                ._semantic_search(
                    db=db,
                    query=(
                        candidate_query.semantic_query
                        or query_text
                    ),
                )
            )

            return candidate_query, results

        # ---------------------------------------------------------
        # STEP 3: Role-based search
        # ---------------------------------------------------------

        if (
            candidate_query.intent
            == QueryIntent.ROLE_SEARCH
        ):
            results = (
                NaturalLanguageScreeningService
                ._semantic_search(
                    db=db,
                    query=(
                        candidate_query.role
                        or query_text
                    ),
                )
            )

            return candidate_query, results

        # ---------------------------------------------------------
        # STEP 4: Structured candidate retrieval
        # ---------------------------------------------------------

        candidates = (
            CandidateSearchService.search_candidates(
                db=db,
                query=candidate_query,
            )
        )

        # ---------------------------------------------------------
        # STEP 5: Convert query into temporary JobCreate
        # ---------------------------------------------------------

        job_data = (
            NaturalLanguageScreeningService
            ._build_job_data(
                candidate_query
            )
        )

        # ---------------------------------------------------------
        # STEP 6: Create embedding only when semantic matching
        # ---------------------------------------------------------

        query_embedding: list[float] | None = None

        if candidate_query.intent == QueryIntent.HYBRID_SEARCH:

            semantic_query = (
                candidate_query.semantic_query
                or candidate_query.role
                or query_text
            )

            embedding_service = EmbeddingService()

            query_embedding = (
                embedding_service.generate_embedding(
                    semantic_query
                )
            )

        # ---------------------------------------------------------
        # STEP 7: Run existing matching engine
        # ---------------------------------------------------------

        results: list[
            CandidateJobMatchResult
        ] = []

        for candidate in candidates:

            result = (
                MatchingService
                .match_candidate_to_job_data(
                    db=db,
                    job_data=job_data,
                    candidate=candidate,
                    jd_embedding=query_embedding,
                )
            )

            results.append(result)

        # ---------------------------------------------------------
        # STEP 8: Sort by semantic similarity
        # ---------------------------------------------------------

        results = (
            NaturalLanguageScreeningService._rank_results(
                results=results,
                intent=candidate_query.intent,
            )
        )

        return candidate_query, results

    # =============================================================
    # SEMANTIC SEARCH
    # =============================================================

    @staticmethod
    def _semantic_search(
        db: Session,
        query: str,
    ) -> list[CandidateJobMatchResult]:

        from app.services.candidate_semantic_search_service import (
            CandidateSemanticSearchService,
        )

        semantic_results = (
            CandidateSemanticSearchService
            .search_candidates(
                db=db,
                query=query,
            )
        )

        results: list[
            CandidateJobMatchResult
        ] = []

        for candidate, similarity in semantic_results:

            result = CandidateJobMatchResult(
                job_id=None,
                candidate_id=candidate.id,
                semantic_similarity=similarity,
            )

            results.append(result)

        return results

    # =============================================================
    # BUILD TEMPORARY JOB DATA
    # =============================================================

    @staticmethod
    def _build_job_data(
        query: CandidateQuery,
    ) -> JobCreate:

        skills: list[JobSkill] = []

        # ---------------------------------------------------------
        # Convert query skills into JobSkill objects
        # ---------------------------------------------------------

        for skill in query.skills:

            requirement_type = (
                JobSkillRequirementType.REQUIRED
                if skill.required
                else JobSkillRequirementType.PREFERRED
            )

            importance = (
                JobSkillImportance.HIGH
                if skill.required
                else JobSkillImportance.MEDIUM
            )

            skills.append(
                JobSkill(
                    name=skill.name,
                    normalized_name=(
                        skill.name
                        .strip()
                        .lower()
                    ),
                    requirement_type=(
                        requirement_type
                    ),
                    importance=importance,
                )
            )

        # ---------------------------------------------------------
        # Convert education requirement
        # ---------------------------------------------------------

        education: list[JobEducation] = []

        if query.education:

            education.append(
                JobEducation(
                    degree=query.education,
                    required=True,
                )
            )

        # ---------------------------------------------------------
        # Convert role into a qualification
        # ---------------------------------------------------------

        qualifications: list[JobRequirement] = []

        if query.role:

            qualifications.append(
                JobRequirement(
                    content=(
                        f"Candidate suitable for "
                        f"{query.role} role"
                    ),
                    required=True,
                )
            )

        # ---------------------------------------------------------
        # Build temporary JobCreate
        # ---------------------------------------------------------

        return JobCreate(
            title=(
                query.role
                or "Ad-hoc Candidate Search"
            ),

            location=query.location,

            experience={
                "minimum_years": (
                    query.minimum_experience_years
                ),
                "maximum_years": (
                    query.maximum_experience_years
                ),
            },

            skills=skills,

            education=education,

            qualifications=qualifications,

            description=query.semantic_query,
        )

    
    # ========================================
    # Ranking Candidates 
    # ========================================
    @staticmethod
    def _rank_results(
        results: list[CandidateJobMatchResult],
        intent: QueryIntent,
    ) -> list[CandidateJobMatchResult]:

        if intent == QueryIntent.SKILL_SEARCH:
            return sorted(
                results,
                key=lambda result: (
                    result.skills.matched_count,
                    -result.skills.missing_required_count,
                ),
                reverse=True,
            )

        if intent == QueryIntent.EXPERIENCE_SEARCH:
            return sorted(
                results,
                key=lambda result: (
                    result.experience.candidate_years
                    if result.experience.candidate_years is not None
                    else -1.0
                ),
                reverse=True,
            )

        if intent in {
            QueryIntent.ROLE_SEARCH,
            QueryIntent.SEMANTIC_SEARCH,
        }:
            return sorted(
                results,
                key=lambda result: (
                    result.semantic_similarity
                    if result.semantic_similarity is not None
                    else -1.0
                ),
                reverse=True,
            )

        if intent == QueryIntent.HYBRID_SEARCH:
            return sorted(
                results,
                key=lambda result: (
                    result.skills.missing_required_count == 0,
                    result.skills.matched_count,
                    result.experience.meets_minimum is True,
                    result.semantic_similarity
                    if result.semantic_similarity is not None
                    else -1.0,
                ),
                reverse=True,
            )

        return results