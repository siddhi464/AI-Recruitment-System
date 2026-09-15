from datetime import date, datetime
from difflib import SequenceMatcher
import re
from app.services.embedding_service import EmbeddingService
from sqlalchemy.orm import Session
from app.schemas.job import JobCreate
from app.config.embedding_config import EMBEDDING_MODEL_NAME
from app.models.candidate import Candidate
from app.models.job import Job
from app.repositories.embedding_repository import EmbeddingRepository
from app.schemas.matching import (
    CandidateJobMatchResult,
    EducationMatch,
    EducationMatchingResult,
    ExperienceMatchingResult,
    LocationMatchingResult,
    SkillMatch,
    SkillMatchingResult,
)


# =========================================================
# Normalization Helpers
# =========================================================

def normalize_text(value: str | None) -> str:
    """
    Normalize general text for deterministic comparisons.
    """
    if not value:
        return ""

    return " ".join(
        value.lower().strip().split()
    )


def normalize_skill(value: str | None) -> str:
    """
    Normalize a skill name for comparison.

    Handles common formatting differences but does not
    attempt to determine whether technically different
    skills are related.
    """
    normalized = normalize_text(value)

    if not normalized:
        return ""

    # Normalize Unicode dash characters.
    normalized = normalized.replace("–", "-")
    normalized = normalized.replace("—", "-")

    # Normalize underscores.
    normalized = normalized.replace("_", " ")

    # Normalize spaces around punctuation.
    normalized = re.sub(r"\s*\.\s*", ".", normalized)
    normalized = re.sub(r"\s*-\s*", "-", normalized)

    return " ".join(normalized.split())


# =========================================================
# Skill Alias Normalization
# =========================================================

SKILL_ALIASES = {
    # Python
    "py": "python",
    "python3": "python",
    "python 3": "python",

    # JavaScript
    "js": "javascript",
    "jscript": "javascript",

    # TypeScript
    "ts": "typescript",

    # React
    "react.js": "react",
    "reactjs": "react",
    "react js": "react",

    # Node
    "node.js": "node",
    "nodejs": "node",
    "node js": "node",

    # PostgreSQL
    "postgres": "postgresql",
    "postgres sql": "postgresql",
    "postgresql db": "postgresql",
    "postgres database": "postgresql",

    # MongoDB
    "mongo": "mongodb",
    "mongo db": "mongodb",
    "mongo database": "mongodb",

    # REST
    "rest api": "rest",
    "rest apis": "rest",
    "restful api": "rest",
    "restful apis": "rest",

    # Cloud
    "amazon web services": "aws",
    "aws cloud": "aws",

    "google cloud platform": "gcp",
    "google cloud": "gcp",

    "microsoft azure": "azure",
    "ms azure": "azure",

    # AI / ML
    "machine learning": "ml",
    "artificial intelligence": "ai",
}


def canonicalize_skill(value: str | None) -> str:
    """
    Convert a skill into its canonical comparison form.
    """
    normalized = normalize_skill(value)

    if not normalized:
        return ""

    return SKILL_ALIASES.get(
        normalized,
        normalized,
    )


# =========================================================
# Fuzzy Skill Matching
# =========================================================

def calculate_skill_similarity(
    skill_a: str,
    skill_b: str,
) -> float:
    """
    Calculate character-based similarity between two skills.
    """
    normalized_a = normalize_skill(skill_a)
    normalized_b = normalize_skill(skill_b)

    if not normalized_a or not normalized_b:
        return 0.0

    return SequenceMatcher(
        None,
        normalized_a,
        normalized_b,
    ).ratio()


def fuzzy_skill_match(
    skill_a: str,
    skill_b: str,
    threshold: float = 0.90,
) -> bool:
    """
    Determine whether two skills are sufficiently similar
    to be considered a fuzzy match.
    """
    return (
        calculate_skill_similarity(
            skill_a,
            skill_b,
        )
        >= threshold
    )


# =========================================================
# Skill Comparison
# =========================================================

def compare_skills(
    job_skill: str,
    candidate_skill: str,
) -> str | None:
    """
    Compare a job skill against a candidate skill.

    Returns:
        exact
        alias
        fuzzy
        None
    """
    if not job_skill or not candidate_skill:
        return None

    normalized_job = normalize_skill(job_skill)
    normalized_candidate = normalize_skill(candidate_skill)

    if not normalized_job or not normalized_candidate:
        return None

    # -----------------------------------------------------
    # Exact normalized match
    # -----------------------------------------------------

    if normalized_job == normalized_candidate:
        return "exact"

    # -----------------------------------------------------
    # Alias / canonical match
    # -----------------------------------------------------

    canonical_job = canonicalize_skill(job_skill)
    canonical_candidate = canonicalize_skill(candidate_skill)

    if (
        canonical_job
        and canonical_candidate
        and canonical_job == canonical_candidate
    ):
        return "alias"

    # -----------------------------------------------------
    # Fuzzy match
    # -----------------------------------------------------

    if fuzzy_skill_match(
        normalized_job,
        normalized_candidate,
    ):
        return "fuzzy"

    return None


# =========================================================
# Education Helpers
# =========================================================

def _normalize_education_text(
    value: str | None,
) -> str | None:
    """
    Normalize education-related text.
    """
    if not value:
        return None

    value = value.strip().lower()

    # Normalize punctuation.
    value = re.sub(r"[.,]", "", value)

    # Normalize ampersands.
    value = value.replace("&", " and ")

    # Normalize repeated whitespace.
    value = re.sub(r"\s+", " ", value)

    return value.strip() or None


def _normalize_degree_level(
    degree: str | None,
    minimum_level: str | None = None,
) -> str | None:
    """
    Convert degree representations into broad academic levels.

    Examples:
        B.Tech -> bachelor
        BTech  -> bachelor
        B.S.   -> bachelor
        M.Tech -> master
        MBA    -> master
        PhD    -> doctorate
    """
    degree_text = _normalize_education_text(degree)
    level_text = _normalize_education_text(minimum_level)

    combined = " ".join(
        value
        for value in [degree_text, level_text]
        if value
    )

    if not combined:
        return None

    # -----------------------------------------------------
    # Doctorate
    # -----------------------------------------------------

    doctorate_patterns = [
        r"\bphd\b",
        r"\bph d\b",
        r"\bdoctor of philosophy\b",
        r"\bdoctorate\b",
        r"\bdoctoral\b",
        r"\bdoctor\b",
    ]

    if any(
        re.search(pattern, combined)
        for pattern in doctorate_patterns
    ):
        return "doctorate"

    # -----------------------------------------------------
    # Master
    # -----------------------------------------------------

    master_patterns = [
        r"\bmtech\b",
        r"\bm tech\b",
        r"\bmaster of technology\b",
        r"\bmaster of engineering\b",
        r"\bms\b",
        r"\bm s\b",
        r"\bmaster of science\b",
        r"\bmsc\b",
        r"\bm sc\b",
        r"\bmca\b",
        r"\bmaster of computer applications\b",
        r"\bmba\b",
        r"\bmaster of business administration\b",
        r"\bmaster\b",
        r"\bmasters\b",
        r"\bpostgraduate\b",
        r"\bpost graduate\b",
    ]

    if any(
        re.search(pattern, combined)
        for pattern in master_patterns
    ):
        return "master"

    # -----------------------------------------------------
    # Bachelor
    # -----------------------------------------------------

    bachelor_patterns = [
        r"\bbtech\b",
        r"\bb tech\b",
        r"\bbachelor of technology\b",
        r"\bbe\b",
        r"\bb e\b",
        r"\bbachelor of engineering\b",
        r"\bbs\b",
        r"\bb s\b",
        r"\bbachelor of science\b",
        r"\bbsc\b",
        r"\bb sc\b",
        r"\bbca\b",
        r"\bbachelor of computer applications\b",
        r"\bba\b",
        r"\bb a\b",
        r"\bbachelor of arts\b",
        r"\bbachelor\b",
        r"\bbachelors\b",
        r"\bundergraduate\b",
        r"\bunder graduate\b",
    ]

    if any(
        re.search(pattern, combined)
        for pattern in bachelor_patterns
    ):
        return "bachelor"

    return None


def _normalize_field(
    field: str | None,
) -> str | None:
    """
    Normalize field of study.

    This intentionally does not aggressively merge
    technically different disciplines.
    """
    field = _normalize_education_text(field)

    if not field:
        return None

    aliases = {
        "computer science engineering": "computer science",
        "computer science and engineering": "computer science",
        "computer science & engineering": "computer science",
        "cs": "computer science",
        "cse": "computer science",

        "information technology": "information technology",
        "it": "information technology",

        "electronics and communication engineering":
            "electronics communication engineering",

        "electronics communication engineering":
            "electronics communication engineering",

        "ece":
            "electronics communication engineering",
    }

    return aliases.get(field, field)


def _match_degree_level(
    required_degree: str | None,
    required_level: str | None,
    candidate_degree: str | None,
) -> str:
    """
    Compare academic levels.

    Returns:
        MATCH
        NO_MATCH
        UNKNOWN
    """
    required_level_normalized = _normalize_degree_level(
        degree=required_degree,
        minimum_level=required_level,
    )

    candidate_level = _normalize_degree_level(
        degree=candidate_degree,
    )

    if (
        required_level_normalized is None
        or candidate_level is None
    ):
        return "UNKNOWN"

    level_rank = {
        "bachelor": 1,
        "master": 2,
        "doctorate": 3,
    }

    required_rank = level_rank.get(
        required_level_normalized
    )

    candidate_rank = level_rank.get(
        candidate_level
    )

    if (
        required_rank is None
        or candidate_rank is None
    ):
        return "UNKNOWN"

    # Higher degree satisfies a lower minimum.
    if candidate_rank >= required_rank:
        return "MATCH"

    return "NO_MATCH"


def _match_field(
    required_field: str | None,
    candidate_field: str | None,
) -> str:
    """
    Compare fields of study.

    Returns:
        MATCH
        NO_MATCH
        UNKNOWN
    """
    required = _normalize_field(required_field)
    candidate = _normalize_field(candidate_field)

    if not required or not candidate:
        return "UNKNOWN"

    if required == candidate:
        return "MATCH"

    # Only allow clearly expressed specialization relationships.
    if (
        required in candidate
        or candidate in required
    ):
        return "MATCH"

    return "NO_MATCH"


def _match_education(
    job: Job | JobCreate,
    candidate: Candidate,
) -> EducationMatchingResult:
    """
    Match job education requirements against candidate
    education records.
    """
    job_educations = (
        getattr(job, "education", None) or []
    )

    candidate_educations = (
        getattr(candidate, "education", None) or []
    )

    result = EducationMatchingResult()

    # -----------------------------------------------------
    # No education requirement
    # -----------------------------------------------------

    if not job_educations:
        return result

    # -----------------------------------------------------
    # Candidate has no education records
    # -----------------------------------------------------

    if not candidate_educations:
        for requirement in job_educations:
            requirement_text = " ".join(
                value
                for value in [
                    getattr(requirement, "degree", None),
                    getattr(
                        requirement,
                        "field_of_study",
                        None,
                    ),
                    getattr(
                        requirement,
                        "minimum_level",
                        None,
                    ),
                ]
                if value
            )

            status = (
                "UNKNOWN"
                if getattr(
                    requirement,
                    "required",
                    False,
                )
                else "UNKNOWN"
            )

            result.requirements.append(
                EducationMatch(
                    requirement=requirement_text or None,
                    status=status,
                    match_type="unknown",
                    candidate_degree=None,
                    candidate_field_of_study=None,
                )
            )

            if getattr(
                requirement,
                "required",
                False,
            ):
                result.unknown_required_count += 1

        return result

    # -----------------------------------------------------
    # Match every requirement
    # -----------------------------------------------------

    for requirement in job_educations:
        requirement_degree = getattr(
            requirement,
            "degree",
            None,
        )

        requirement_field = getattr(
            requirement,
            "field_of_study",
            None,
        )

        requirement_level = getattr(
            requirement,
            "minimum_level",
            None,
        )

        requirement_required = bool(
            getattr(
                requirement,
                "required",
                False,
            )
        )

        requirement_text = " ".join(
            value
            for value in [
                requirement_degree,
                requirement_field,
                requirement_level,
            ]
            if value
        )

        best_match = None
        best_rank = -1

        for education in candidate_educations:
            candidate_degree = getattr(
                education,
                "degree",
                None,
            )

            candidate_field = getattr(
                education,
                "field_of_study",
                None,
            )

            degree_status = _match_degree_level(
                required_degree=requirement_degree,
                required_level=requirement_level,
                candidate_degree=candidate_degree,
            )

            field_status = _match_field(
                required_field=requirement_field,
                candidate_field=candidate_field,
            )

            # -------------------------------------------------
            # Overall status
            # -------------------------------------------------

            if (
                degree_status == "NO_MATCH"
                or field_status == "NO_MATCH"
            ):
                overall_status = "NO_MATCH"

            elif (
                degree_status == "MATCH"
                and field_status in {"MATCH", "UNKNOWN"}
            ):
                overall_status = "MATCH"

            elif (
                field_status == "MATCH"
                and degree_status == "UNKNOWN"
            ):
                overall_status = "MATCH"

            elif (
                degree_status == "UNKNOWN"
                and field_status == "UNKNOWN"
            ):
                overall_status = "UNKNOWN"

            else:
                overall_status = "NO_MATCH"

            # MATCH > UNKNOWN > NO_MATCH
            rank = {
                "MATCH": 2,
                "UNKNOWN": 1,
                "NO_MATCH": 0,
            }[overall_status]

            if rank > best_rank:
                best_rank = rank
                best_match = (
                    education,
                    overall_status,
                    degree_status,
                    field_status,
                )

            # Perfect match: nothing better exists.
            if (
                overall_status == "MATCH"
                and degree_status == "MATCH"
                and field_status == "MATCH"
            ):
                break

        if best_match is None:
            continue

        (
            education,
            overall_status,
            degree_status,
            field_status,
        ) = best_match

        # -----------------------------------------------------
        # Match type
        # -----------------------------------------------------

        if overall_status == "MATCH":
            if (
                degree_status == "MATCH"
                and field_status == "MATCH"
            ):
                match_type = "degree_and_field"

            elif degree_status == "MATCH":
                match_type = "degree"

            elif field_status == "MATCH":
                match_type = "field"

            else:
                match_type = "match"

        elif overall_status == "UNKNOWN":
            match_type = "unknown"

        else:
            match_type = "no_match"

        result.requirements.append(
            EducationMatch(
                requirement=requirement_text or None,
                status=overall_status,
                match_type=match_type,
                candidate_degree=getattr(
                    education,
                    "degree",
                    None,
                ),
                candidate_field_of_study=getattr(
                    education,
                    "field_of_study",
                    None,
                ),
            )
        )

        # -----------------------------------------------------
        # Counters
        # -----------------------------------------------------

        if overall_status == "MATCH":
            result.matched_count += 1

        elif (
            requirement_required
            and overall_status == "NO_MATCH"
        ):
            result.missing_required_count += 1

        elif (
            requirement_required
            and overall_status == "UNKNOWN"
        ):
            result.unknown_required_count += 1

    return result


# =========================================================
# Semantic Similarity
# =========================================================

def calculate_cosine_similarity(
    vector_a: list[float],
    vector_b: list[float],
) -> float:
    """
    Calculate cosine similarity.

    Embeddings generated by the configured embedding service
    are expected to be normalized, so the dot product is
    equivalent to cosine similarity.
    """
    if not vector_a or not vector_b:
        raise ValueError(
            "Cannot calculate similarity from empty embeddings"
        )

    if len(vector_a) != len(vector_b):
        raise ValueError(
            "Embedding dimensions do not match"
        )

    similarity = sum(
        a * b
        for a, b in zip(vector_a, vector_b)
    )

    # Protect against tiny floating-point overflow.
    return max(-1.0, min(1.0, float(similarity)))


# =========================================================
# Experience Calculation Helpers
# =========================================================

def _parse_experience_date(
    value: str | None,
    is_end_date: bool = False,
) -> date | None:
    """
    Convert common resume date formats into a date.

    Supported:
        2020
        2020-01
        01/2020
        Jan 2020
        January 2020
        2020-01-15
        15-01-2020
        15/01/2020
    """
    if not value:
        return None

    normalized = value.strip().lower()

    if not normalized:
        return None

    # -----------------------------------------------------
    # Current employment
    # -----------------------------------------------------

    if normalized in {
        "present",
        "current",
        "now",
        "ongoing",
    }:
        return date.today()

    # -----------------------------------------------------
    # Full date
    # -----------------------------------------------------

    for fmt in (
        "%Y-%m-%d",
        "%d-%m-%Y",
        "%d/%m/%Y",
    ):
        try:
            return datetime.strptime(
                normalized,
                fmt,
            ).date()
        except ValueError:
            continue

    # -----------------------------------------------------
    # Month / year
    # -----------------------------------------------------

    for fmt in (
        "%Y-%m",
        "%m/%Y",
        "%m-%Y",
        "%b %Y",
        "%B %Y",
    ):
        try:
            parsed = datetime.strptime(
                normalized,
                fmt,
            ).date()

            if not is_end_date:
                return parsed

            # Return last day of the month.
            if parsed.month == 12:
                next_month = date(
                    parsed.year + 1,
                    1,
                    1,
                )
            else:
                next_month = date(
                    parsed.year,
                    parsed.month + 1,
                    1,
                )

            return next_month - date.resolution

        except ValueError:
            continue

    # -----------------------------------------------------
    # Year only
    # -----------------------------------------------------

    year_match = re.fullmatch(
        r"(19|20)\d{2}",
        normalized,
    )

    if year_match:
        year = int(normalized)

        if is_end_date:
            return date(
                year,
                12,
                31,
            )

        return date(
            year,
            1,
            1,
        )

    return None


def _calculate_work_experience_years(
    candidate: Candidate,
) -> float | None:
    """
    Calculate total professional experience from work history.

    Overlapping employment periods are merged so simultaneous
    jobs are not double-counted.
    """
    periods: list[tuple[date, date]] = []

    for experience in (
        getattr(candidate, "work_experiences", None) or []
    ):
        start = _parse_experience_date(
            getattr(
                experience,
                "start_date",
                None,
            ),
            is_end_date=False,
        )

        end = _parse_experience_date(
            getattr(
                experience,
                "end_date",
                None,
            ),
            is_end_date=True,
        )

        # Current employment always ends today.
        if getattr(
            experience,
            "is_current",
            False,
        ):
            end = date.today()

        if not start or not end:
            continue

        if end < start:
            continue

        periods.append(
            (start, end)
        )

    if not periods:
        return None

    # -----------------------------------------------------
    # Sort by start date
    # -----------------------------------------------------

    periods.sort(
        key=lambda period: period[0]
    )

    # -----------------------------------------------------
    # Merge overlapping periods
    # -----------------------------------------------------

    merged_periods: list[
        tuple[date, date]
    ] = []

    for start, end in periods:
        if not merged_periods:
            merged_periods.append(
                (start, end)
            )
            continue

        previous_start, previous_end = (
            merged_periods[-1]
        )

        # Overlap or directly adjacent period.
        if start <= previous_end:
            merged_periods[-1] = (
                previous_start,
                max(previous_end, end),
            )
        else:
            merged_periods.append(
                (start, end)
            )

    total_days = sum(
        (end - start).days + 1
        for start, end in merged_periods
    )

    return round(
        total_days / 365.25,
        1,
    )


# =========================================================
# Matching Service
# =========================================================

class MatchingService:

    # =====================================================
    # Main Match
    # =====================================================

    @staticmethod
    def match_candidate_to_job(
        db: Session,
        job: Job,
        candidate: Candidate,
    ) -> CandidateJobMatchResult:
        """
        Match one candidate against one job.
        """
        semantic_similarity = (
            MatchingService._calculate_semantic_similarity(
                db=db,
                job=job,
                candidate=candidate,
            )
        )

        skills = MatchingService._match_skills(
            job=job,
            candidate=candidate,
        )

        experience = MatchingService._match_experience(
            job=job,
            candidate=candidate,
        )

        education = MatchingService._match_education(
            job=job,
            candidate=candidate,
        )

        location = MatchingService._match_location(
            job=job,
            candidate=candidate,
        )

        return CandidateJobMatchResult(
            job_id=job.id,
            candidate_id=candidate.id,
            semantic_similarity=semantic_similarity,
            skills=skills,
            experience=experience,
            education=education,
            location=location,
        )

        # =====================================================
    # Match Candidate Against In-Memory Job Data
    # =====================================================

    @staticmethod
    def match_candidate_to_job_data(
        db: Session,
        job_data: JobCreate,
        candidate: Candidate,
        jd_embedding: list[float] | None = None,
    ) -> CandidateJobMatchResult:
        """
        Match one candidate against an in-memory JobCreate.

        Used for ad-hoc JD screening.

        The JD is not persisted as a Job.
        The embedding is generated by the screening layer
        once and reused for every candidate.
        """

        # -------------------------------------------------
        # Get candidate embedding
        # -------------------------------------------------

        candidate_embedding_record = (
            EmbeddingRepository.get_by_entity(
                db=db,
                entity_type="candidate",
                entity_id=candidate.id,
                model_name=EMBEDDING_MODEL_NAME,
            )
        )

        semantic_similarity = None

        if candidate_embedding_record and jd_embedding is not None:
            semantic_similarity = (
                calculate_cosine_similarity(
                    jd_embedding,
                    candidate_embedding_record.embedding,
                )
            )

        # -------------------------------------------------
        # Structured matching
        # -------------------------------------------------

        skills = MatchingService._match_skills(
            job=job_data,
            candidate=candidate,
        )

        experience = MatchingService._match_experience(
            job=job_data,
            candidate=candidate,
        )

        education = MatchingService._match_education(
            job=job_data,
            candidate=candidate,
        )

        location = MatchingService._match_location(
            job=job_data,
            candidate=candidate,
        )

        return CandidateJobMatchResult(
            job_id=None,
            candidate_id=candidate.id,
            semantic_similarity=semantic_similarity,
            skills=skills,
            experience=experience,
            education=education,
            location=location,
        )
    
    # =====================================================
    # Semantic Similarity
    # =====================================================

    @staticmethod
    def _calculate_semantic_similarity(
        db: Session,
        job: Job,
        candidate: Candidate,
    ) -> float | None:
        """
        Calculate semantic similarity using stored embeddings.

        Returns None if either embedding does not exist.
        """
        job_embedding = (
            EmbeddingRepository.get_by_entity(
                db=db,
                entity_type="job",
                entity_id=job.id,
                model_name=EMBEDDING_MODEL_NAME,
            )
        )

        candidate_embedding = (
            EmbeddingRepository.get_by_entity(
                db=db,
                entity_type="candidate",
                entity_id=candidate.id,
                model_name=EMBEDDING_MODEL_NAME,
            )
        )

        if not job_embedding or not candidate_embedding:
            return None

        return calculate_cosine_similarity(
            job_embedding.embedding,
            candidate_embedding.embedding,
        )

    # =====================================================
    # Skill Matching
    # =====================================================

    @staticmethod
    def _match_skills(
        job: Job | JobCreate,
        candidate: Candidate,
    ) -> SkillMatchingResult:
        """
        Match job skills against candidate skill evidence.
        """
        required_matches: list[SkillMatch] = []
        preferred_matches: list[SkillMatch] = []

        matched_required = 0
        matched_preferred = 0

        missing_required = 0
        missing_preferred = 0

        candidate_evidence = (
            getattr(
                candidate,
                "skill_evidence",
                None,
            )
            or []
        )

        match_priority: dict[str, int] = {
            "exact": 4,
            "alias": 3,
            "fuzzy": 1,
        }


        # -----------------------------------------------------
        # Iterate through job skills
        # -----------------------------------------------------

        for job_skill in (
            getattr(job, "skills", None) or []
        ):
            job_skill_name = (
                getattr(job_skill, "name", None)
                or getattr(
                    job_skill,
                    "normalized_name",
                    None,
                )
            )

            if not job_skill_name:
                continue

            matched_evidence = None
            matched_candidate_skill = None
            match_type = None

            # -------------------------------------------------
            # Compare against candidate evidence
            # -------------------------------------------------

            for evidence in candidate_evidence:
                candidate_skill_names: list[str] = []

                skill = getattr(
                    evidence,
                    "skill",
                    None,
                )

                if skill:
                    canonical_name = getattr(
                        skill,
                        "canonical_name",
                        None,
                    )

                    if canonical_name:
                        candidate_skill_names.append(
                            canonical_name
                        )

                    skill_name = getattr(
                        skill,
                        "name",
                        None,
                    )

                    if (
                        skill_name
                        and skill_name
                        not in candidate_skill_names
                    ):
                        candidate_skill_names.append(
                            skill_name
                        )

                candidate_skill_names.extend(
                    getattr(
                        evidence,
                        "aliases_detected",
                        None,
                    )
                    or []
                )

                # Remove empty/duplicate values.
                candidate_skill_names = list(
                    dict.fromkeys(
                        name
                        for name in candidate_skill_names
                        if name
                    )
                )

                for candidate_skill_name in (
                    candidate_skill_names
                ):
                    current_match_type = compare_skills(
                        job_skill=job_skill_name,
                        candidate_skill=candidate_skill_name,
                    )

                    if current_match_type is None:
                        continue

                    current_priority = match_priority.get(
                        current_match_type,
                        0,
                    )

                    existing_priority = (
                        match_priority.get(match_type, 0)
                        if match_type is not None
                        else 0
                    )


                    if (
                        matched_evidence is None
                        or current_priority > existing_priority
                    ):
                        matched_evidence = evidence
                        matched_candidate_skill = (
                            candidate_skill_name
                        )
                        match_type = current_match_type

            # -------------------------------------------------
            # Build result
            # -------------------------------------------------

            matched = matched_evidence is not None

            candidate_skill = (
                matched_candidate_skill
                if matched
                else None
            )

            years_of_experience = None
            proficiency = None
            evidence_count = None

            if matched_evidence:
                years_of_experience = getattr(
                    matched_evidence,
                    "years_of_experience",
                    None,
                )

                proficiency = getattr(
                    matched_evidence,
                    "proficiency",
                    None,
                )

                evidence_count = getattr(
                    matched_evidence,
                    "evidence_count",
                    None,
                )

                skill = getattr(
                    matched_evidence,
                    "skill",
                    None,
                )

                if skill:
                    candidate_skill = (
                        getattr(
                            skill,
                            "canonical_name",
                            None,
                        )
                        or candidate_skill
                    )

            result = SkillMatch(
                name=job_skill_name,
                matched=matched,
                match_type=match_type,
                candidate_skill=candidate_skill,
                years_of_experience=years_of_experience,
                proficiency=proficiency,
                evidence_count=evidence_count,
            )

            # -------------------------------------------------
            # Required vs preferred
            # -------------------------------------------------

            requirement_type = normalize_text(
                getattr(
                    job_skill,
                    "requirement_type",
                    None,
                )
            )

            importance = normalize_text(
                getattr(
                    job_skill,
                    "importance",
                    None,
                )
            )

            is_preferred = (
                requirement_type == "preferred"
                or importance in {
                    "preferred",
                    "nice_to_have",
                    "nice-to-have",
                }
            )

            if is_preferred:
                preferred_matches.append(result)

                if matched:
                    matched_preferred += 1
                else:
                    missing_preferred += 1

            else:
                required_matches.append(result)

                if matched:
                    matched_required += 1
                else:
                    missing_required += 1

        return SkillMatchingResult(
            required=required_matches,
            preferred=preferred_matches,
            matched_count=(
                matched_required
                + matched_preferred
            ),
            missing_required_count=missing_required,
            missing_preferred_count=missing_preferred,
        )

    # =====================================================
    # Experience Matching
    # =====================================================

    @staticmethod
    def _match_experience(
        job: Job | JobCreate,
        candidate: Candidate,
    ) -> ExperienceMatchingResult:
        """
        Match candidate professional experience against
        job experience requirements.

        Supports both:
        - persisted SQLAlchemy Job
        - in-memory JobCreate
        """

        # -------------------------------------------------
        # Read experience requirements
        # -------------------------------------------------

        if isinstance(job, JobCreate):
            required_minimum = (
                float(job.experience.minimum_years)
                if job.experience.minimum_years is not None
                else None
            )

            required_maximum = (
                float(job.experience.maximum_years)
                if job.experience.maximum_years is not None
                else None
            )

        else:
            required_minimum = (
                float(job.min_experience_years)
                if job.min_experience_years is not None
                else None
            )

            required_maximum = (
                float(job.max_experience_years)
                if job.max_experience_years is not None
                else None
            )

        # -------------------------------------------------
        # Calculate candidate experience
        # -------------------------------------------------

        candidate_years = (
            _calculate_work_experience_years(
                candidate
            )
        )

        # -------------------------------------------------
        # Fall back to stored profile value
        # -------------------------------------------------

        if candidate_years is None:
            profile = getattr(
                candidate,
                "professional_profile",
                None,
            )

            if (
                profile
                and profile.total_experience_years
                is not None
            ):
                candidate_years = float(
                    profile.total_experience_years
                )

        # -------------------------------------------------
        # Experience unavailable
        # -------------------------------------------------

        if candidate_years is None:
            return ExperienceMatchingResult(
                required_minimum_years=required_minimum,
                required_maximum_years=required_maximum,
                candidate_years=None,
                status="UNKNOWN",
                meets_minimum=None,
                within_required_range=None,
            )

        # -------------------------------------------------
        # Minimum requirement
        # -------------------------------------------------

        meets_minimum = None

        if required_minimum is not None:
            meets_minimum = (
                candidate_years >= required_minimum
            )

        # -------------------------------------------------
        # Required range
        # -------------------------------------------------

        if (
            required_minimum is not None
            and required_maximum is not None
        ):
            within_required_range = (
                required_minimum
                <= candidate_years
                <= required_maximum
            )

        elif required_minimum is not None:
            within_required_range = (
                candidate_years >= required_minimum
            )

        elif required_maximum is not None:
            within_required_range = (
                candidate_years <= required_maximum
            )

        else:
            within_required_range = None

        # -------------------------------------------------
        # Overall status
        # -------------------------------------------------

        if within_required_range is True:
            status = "MATCH"

        elif within_required_range is False:
            status = "NO_MATCH"

        else:
            status = "UNKNOWN"

        return ExperienceMatchingResult(
            required_minimum_years=required_minimum,
            required_maximum_years=required_maximum,
            candidate_years=candidate_years,
            status=status,
            meets_minimum=meets_minimum,
            within_required_range=within_required_range,
        )
    # =====================================================
    # Education Matching
    # =====================================================

    @staticmethod
    def _match_education(
        job: Job | JobCreate,
        candidate: Candidate,
    ) -> EducationMatchingResult:
        """
        Delegate to the single canonical education matcher.

        Keeping this method on MatchingService preserves the
        existing public/internal API.
        """
        return _match_education(
            job=job,
            candidate=candidate,
        )

    # =====================================================
    # Location Matching
    # =====================================================
    @staticmethod
    def _match_location(
        job: Job | JobCreate,
        candidate: Candidate,
    ) -> LocationMatchingResult:
        """
        Compare job and candidate locations.
        """

        job_location = getattr(
            job,
            "location",
            None,
        )

        candidate_location = getattr(
            candidate,
            "location",
            None,
        )

        # -----------------------------------------------------
        # Normalize safely
        # -----------------------------------------------------

        if job_location is not None:
            job_location = job_location.strip()

        if candidate_location is not None:
            candidate_location = candidate_location.strip()

        # Empty strings should be treated as missing.
        if not job_location:
            job_location = None

        if not candidate_location:
            candidate_location = None

        # -----------------------------------------------------
        # Missing information
        # -----------------------------------------------------

        if job_location is None or candidate_location is None:
            return LocationMatchingResult(
                job_location=job_location,
                candidate_location=candidate_location,
                status="UNKNOWN",
                match_type=None,
            )

        # -----------------------------------------------------
        # Normalize for comparison
        # -----------------------------------------------------

        normalized_job = normalize_text(
            job_location
        )

        normalized_candidate = normalize_text(
            candidate_location
        )

        # -----------------------------------------------------
        # Exact match
        # -----------------------------------------------------

        if normalized_job == normalized_candidate:
            return LocationMatchingResult(
                job_location=job_location,
                candidate_location=candidate_location,
                status="MATCH",
                match_type="exact",
            )

        # -----------------------------------------------------
        # Partial match
        # -----------------------------------------------------

        if (
            normalized_job in normalized_candidate
            or normalized_candidate in normalized_job
        ):
            return LocationMatchingResult(
                job_location=job_location,
                candidate_location=candidate_location,
                status="MATCH",
                match_type="partial",
            )

        # -----------------------------------------------------
        # Different location
        # -----------------------------------------------------

        return LocationMatchingResult(
            job_location=job_location,
            candidate_location=candidate_location,
            status="NO_MATCH",
            match_type="different_location",
        )
