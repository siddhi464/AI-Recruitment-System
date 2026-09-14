from sqlalchemy.orm import Session

from app.models.candidate import Candidate
from app.models.job import Job
from app.models.job_application import JobApplication
from app.services.embedding_service import EmbeddingService
from app.schemas.job import JobCreate
from app.schemas.screening import (
    CandidateScope,
    CandidateScreeningResponse,
    ScreeningRequest,
    ScreeningResponse,
    ScreeningSourceType,
)

from app.services.job_ai_service import extract_job_data
from app.services.matching_service import MatchingService

from app.services.natural_language_screening_service import (
    NaturalLanguageScreeningService,
)

class ScreeningService:

    # =====================================================
    # Main Screening Entry Point
    # =====================================================

    @staticmethod
    def screen_candidates(
        db: Session,
        request: ScreeningRequest,
    ) -> ScreeningResponse:
        """
        Screen candidates against either:

        1. An existing job stored in the database
        2. A newly provided text job description

        This service generates matching analysis only.

        It does NOT:
        - rank candidates
        - reject candidates
        - shortlist candidates
        - make hiring decisions
        """

        # -------------------------------------------------
        # Existing Job
        # -------------------------------------------------

        if (
            request.source_type
            == ScreeningSourceType.EXISTING_JOB
        ):
            return (
                ScreeningService
                ._screen_existing_job(
                    db=db,
                    request=request,
                )
            )

        # -------------------------------------------------
        # Ad-hoc Text JD
        # -------------------------------------------------

        if (
            request.source_type
            == ScreeningSourceType.TEXT_JD
        ):
            return (
                ScreeningService
                ._screen_text_jd(
                    db=db,
                    request=request,
                )
            )

        if ( request.source_type == ScreeningSourceType.NATURAL_LANGUAGE_QUERY ):

            if not request.query_text:
                raise ValueError(
                    "query_text is required for natural language screening."
                )

            candidate_query, results = (
                NaturalLanguageScreeningService.screen(
                    db=db,
                    query_text=request.query_text,
                )
            )

            # -------------------------------------------------
            # Load candidate names once
            # -------------------------------------------------

            candidates = (
                db.query(Candidate)
                .filter(
                    Candidate.id.in_(
                        [
                            result.candidate_id
                            for result in results
                        ]
                    )
                )
                .all()
            )

            candidate_map = {
                candidate.id: candidate
                for candidate in candidates
            }

            # -------------------------------------------------
            # Build screening responses
            # -------------------------------------------------

            matches = []

            for result in results:

                candidate = candidate_map.get(
                    result.candidate_id
                )

                matches.append(
                    CandidateScreeningResponse(
                        **result.model_dump(),

                        candidate_name=(
                            candidate.full_name
                            if candidate
                            else None
                        ),

                        resume_id=None,
                        application_id=None,
                        application_status=None,
                    )
                )

            return ScreeningResponse(
                source_type=(
                    ScreeningSourceType.NATURAL_LANGUAGE_QUERY
                ),
                job_id=None,
                job_title=(
                    candidate_query.role
                    or "Natural Language Candidate Search"
                ),
                candidate_scope=(
                    CandidateScope.ALL_CANDIDATES
                ),
                total_candidates=len(matches),
                matches=matches,
            )
        # Defensive fallback.
        raise ValueError(
            "Unsupported screening source type."
        )

    # =====================================================
    # Existing Job Screening
    # =====================================================

    @staticmethod
    def _screen_existing_job(
        db: Session,
        request: ScreeningRequest,
    ) -> ScreeningResponse:
        """
        Screen candidates against an existing database job.
        """

        job = (
            db.query(Job)
            .filter(
                Job.id == request.job_id
            )
            .first()
        )

        if job is None:
            raise ValueError(
                "Job not found."
            )

        # -------------------------------------------------
        # Determine Candidate Scope
        # -------------------------------------------------

        if (
            request.candidate_scope
            == CandidateScope.ALL_CANDIDATES
        ):
            candidates = (
                db.query(Candidate)
                .order_by(Candidate.id.asc())
                .all()
            )

            matches = [
                ScreeningService
                ._match_existing_job_candidate(
                    db=db,
                    job=job,
                    candidate=candidate,
                )
                for candidate in candidates
            ]

        elif (
            request.candidate_scope
            == CandidateScope.JOB_APPLICANTS
        ):
            matches = (
                ScreeningService
                ._screen_job_applicants(
                    db=db,
                    job=job,
                )
            )

        else:
            raise ValueError(
                "Unsupported candidate scope."
            )

        return ScreeningResponse(
            source_type=(
                ScreeningSourceType.EXISTING_JOB
            ),
            job_id=job.id,
            job_title=job.title,
            candidate_scope=request.candidate_scope,
            total_candidates=len(matches),
            matches=matches,
        )

    # =====================================================
    # Existing Job + One Candidate
    # =====================================================

    @staticmethod
    def _match_existing_job_candidate(
        db: Session,
        job: Job,
        candidate: Candidate,
    ) -> CandidateScreeningResponse:
        """
        Match one database candidate against an existing job.
        """

        match_result = (
            MatchingService.match_candidate_to_job(
                db=db,
                job=job,
                candidate=candidate,
            )
        )

        return CandidateScreeningResponse(
            job_id=match_result.job_id,
            candidate_id=match_result.candidate_id,
            semantic_similarity=(
                match_result.semantic_similarity
            ),
            skills=match_result.skills,
            experience=match_result.experience,
            education=match_result.education,
            location=match_result.location,

            candidate_name=candidate.full_name,
            resume_id=None,
            application_id=None,
            application_status=None,
        )

    # =====================================================
    # Existing Job + Job Applicants
    # =====================================================

    @staticmethod
    def _screen_job_applicants(
        db: Session,
        job: Job,
    ) -> list[CandidateScreeningResponse]:
        """
        Screen only candidates who have applied
        to the specified job.
        """

        applications = (
            db.query(JobApplication)
            .filter(
                JobApplication.job_id == job.id
            )
            .order_by(
                JobApplication.applied_at.asc()
            )
            .all()
        )

        matches: list[
            CandidateScreeningResponse
        ] = []

        for application in applications:

            candidate = (
                db.query(Candidate)
                .filter(
                    Candidate.id
                    == application.candidate_id
                )
                .first()
            )

            # Defensive handling.
            if candidate is None:
                continue

            match_result = (
                MatchingService
                .match_candidate_to_job(
                    db=db,
                    job=job,
                    candidate=candidate,
                )
            )

            # SQLAlchemy may return either an enum
            # or its underlying string value.
            application_status = (
                application.status
            )

            if hasattr(
                application_status,
                "value",
            ):
                application_status = (
                    application_status.value
                )

            matches.append(
                CandidateScreeningResponse(
                    job_id=match_result.job_id,
                    candidate_id=(
                        match_result.candidate_id
                    ),
                    semantic_similarity=(
                        match_result
                        .semantic_similarity
                    ),
                    skills=match_result.skills,
                    experience=(
                        match_result.experience
                    ),
                    education=(
                        match_result.education
                    ),
                    location=match_result.location,

                    candidate_name=(
                        candidate.full_name
                    ),
                    resume_id=application.resume_id,
                    application_id=application.id,
                    application_status=str(
                        application_status
                    ),
                )
            )

        return matches

    # =====================================================
    # Ad-hoc Text JD Screening
    # =====================================================

    @staticmethod
    def _screen_text_jd(
        db: Session,
        request: ScreeningRequest,
    ) -> ScreeningResponse:
        """
        Extract structured job information from an
        ad-hoc JD and screen all candidates.

        The JD is NOT persisted as a Job.
        """

        # -------------------------------------------------
        # Extract structured JD
        # -------------------------------------------------

        if not request.jd_text or not request.jd_text.strip():
            raise ValueError("JD text is required for text-based screening.")

        job_data: JobCreate = extract_job_data(request.jd_text)

        # -------------------------------------------------
        # Generate JD embedding ONCE
        # -------------------------------------------------

        embedding_service = EmbeddingService()

        jd_embedding = (
            embedding_service.generate_embedding(
                request.jd_text
            )
        )

        # -------------------------------------------------
        # Get all candidates
        # -------------------------------------------------

        candidates = (
            db.query(Candidate)
            .order_by(Candidate.id.asc())
            .all()
        )

        matches: list[
            CandidateScreeningResponse
        ] = []

        # -------------------------------------------------
        # Match Every Candidate
        # -------------------------------------------------

        for candidate in candidates:

            match_result = (
                MatchingService
                .match_candidate_to_job_data(
                    db=db,
                    job_data=job_data,
                    candidate=candidate,
                    jd_embedding=jd_embedding,
                )
            )

            matches.append(
                CandidateScreeningResponse(
                    job_id=None,
                    candidate_id=(
                        match_result.candidate_id
                    ),
                    semantic_similarity=(
                        match_result
                        .semantic_similarity
                    ),
                    skills=match_result.skills,
                    experience=(
                        match_result.experience
                    ),
                    education=match_result.education,
                    location=match_result.location,

                    candidate_name=(
                        candidate.full_name
                    ),
                    resume_id=None,
                    application_id=None,
                    application_status=None,
                )
            )

        return ScreeningResponse(
            source_type=(
                ScreeningSourceType.TEXT_JD
            ),
            job_id=None,
            job_title=job_data.title,
            candidate_scope=(
                CandidateScope.ALL_CANDIDATES
            ),
            total_candidates=len(matches),
            matches=matches,
        )