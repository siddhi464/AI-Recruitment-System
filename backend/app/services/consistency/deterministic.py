from dataclasses import dataclass
from datetime import date
from typing import Any

from app.models.resume_flag import (
    ResumeFlagSeverity,
    ResumeFlagSource,
    ResumeFlagType,
)
from app.schemas.resume import Education, WorkExperience


# =========================================================
# Result model
# =========================================================

@dataclass
class FlagResult:
    flag_type: ResumeFlagType
    severity: ResumeFlagSeverity
    title: str
    description: str
    evidence: list[dict[str, Any]]
    source: ResumeFlagSource = ResumeFlagSource.DETERMINISTIC


# =========================================================
# Normalization helpers
# =========================================================

def _normalize_text(value: str | None) -> str:
    if not value:
        return ""

    return " ".join(
        value.lower()
        .strip()
        .replace(",", " ")
        .replace(".", " ")
        .replace("-", " ")
        .split()
    )


def _same_text(
    first: str | None,
    second: str | None,
) -> bool:
    first_normalized = _normalize_text(first)
    second_normalized = _normalize_text(second)

    if not first_normalized or not second_normalized:
        return False

    return first_normalized == second_normalized


# =========================================================
# Date helpers
# =========================================================

_MONTHS = {
    "january": 1,
    "jan": 1,
    "february": 2,
    "feb": 2,
    "march": 3,
    "mar": 3,
    "april": 4,
    "apr": 4,
    "may": 5,
    "june": 6,
    "jun": 6,
    "july": 7,
    "jul": 7,
    "august": 8,
    "aug": 8,
    "september": 9,
    "sep": 9,
    "sept": 9,
    "october": 10,
    "oct": 10,
    "november": 11,
    "nov": 11,
    "december": 12,
    "dec": 12,
}


def _parse_date(
    value: str | None,
    *,
    end_of_period: bool = False,
) -> date | None:
    """
    Parse the normalized date formats produced by resume extraction.

    Supported:
        YYYY
        YYYY-MM
        YYYY-MM-DD

    Month names are also supported defensively.

    For year-only values:
        start -> January 1
        end   -> December 31

    For month-only values:
        start -> first day of month
        end   -> last day of month
    """

    if not value:
        return None

    value = value.strip().lower()

    if value in {
        "present",
        "current",
        "ongoing",
        "now",
        "till date",
        "to date",
    }:
        return date.max

    # -----------------------------------------------------
    # YYYY-MM-DD
    # -----------------------------------------------------

    parts = value.split("-")

    try:
        if len(parts) == 3:
            year, month, day = map(int, parts)
            return date(year, month, day)

        # -------------------------------------------------
        # YYYY-MM
        # -------------------------------------------------

        if len(parts) == 2:
            year = int(parts[0])
            month = int(parts[1])

            if end_of_period:
                if month == 12:
                    next_month = date(year + 1, 1, 1)
                else:
                    next_month = date(year, month + 1, 1)

                return date.fromordinal(
                    next_month.toordinal() - 1
                )

            return date(year, month, 1)

        # -------------------------------------------------
        # YYYY
        # -------------------------------------------------

        if len(parts) == 1:
            year = int(parts[0])

            if end_of_period:
                return date(year, 12, 31)

            return date(year, 1, 1)

    except (ValueError, TypeError):
        pass

    # -----------------------------------------------------
    # Month YYYY
    # -----------------------------------------------------

    normalized = " ".join(value.replace(",", "").split())
    tokens = normalized.split()

    if len(tokens) == 2:
        month_name, year_value = tokens

        month = _MONTHS.get(month_name)

        if month:
            try:
                year = int(year_value)

                if end_of_period:
                    if month == 12:
                        next_month = date(year + 1, 1, 1)
                    else:
                        next_month = date(year, month + 1, 1)

                    return date.fromordinal(
                        next_month.toordinal() - 1
                    )

                return date(year, month, 1)

            except ValueError:
                pass

    return None


def _start_date(
    experience: WorkExperience,
) -> date | None:
    return _parse_date(
        experience.start_date,
        end_of_period=False,
    )


def _end_date(
    experience: WorkExperience,
) -> date | None:
    if experience.is_current and not experience.end_date:
        return date.max

    return _parse_date(
        experience.end_date,
        end_of_period=True,
    )


# =========================================================
# Evidence helpers
# =========================================================

def _employment_evidence(
    experience: WorkExperience,
) -> dict[str, Any]:
    return {
        "company": experience.company,
        "job_title": experience.job_title,
        "start_date": experience.start_date,
        "end_date": experience.end_date,
        "date_precision": experience.date_precision.value,
        "is_current": experience.is_current,
    }


# =========================================================
# 1. Invalid date ranges
# =========================================================

def check_invalid_date_ranges(
    work_experience: list[WorkExperience],
) -> list[FlagResult]:

    flags: list[FlagResult] = []

    for experience in work_experience:
        start = _start_date(experience)
        end = _end_date(experience)

        if start is None or end is None:
            continue

        if end == date.max:
            continue

        if end < start:
            flags.append(
                FlagResult(
                    flag_type=ResumeFlagType.INVALID_DATE_RANGE,
                    severity=ResumeFlagSeverity.WARNING,
                    title="Invalid employment date range",
                    description=(
                        f"{experience.company} / "
                        f"{experience.job_title} has an end date "
                        "earlier than its start date."
                    ),
                    evidence=[
                        _employment_evidence(experience)
                    ],
                )
            )

    return flags


# =========================================================
# 2. Current employment with explicit end date
# =========================================================

def check_current_employment_dates(
    work_experience: list[WorkExperience],
) -> list[FlagResult]:

    flags: list[FlagResult] = []

    for experience in work_experience:

        if not experience.is_current:
            continue

        if not experience.end_date:
            continue

        flags.append(
            FlagResult(
                flag_type=ResumeFlagType.CONFLICTING_EMPLOYMENT_DATES,
                severity=ResumeFlagSeverity.WARNING,
                title="Current employment has an end date",
                description=(
                    f"{experience.company} / "
                    f"{experience.job_title} is marked as current "
                    "but also has an explicit end date."
                ),
                evidence=[
                    _employment_evidence(experience)
                ],
            )
        )

    return flags


# =========================================================
# 3. Employment overlap
# =========================================================

def check_employment_overlaps(
    work_experience: list[WorkExperience],
) -> list[FlagResult]:

    flags: list[FlagResult] = []

    for index, first in enumerate(work_experience):

        first_start = _start_date(first)
        first_end = _end_date(first)

        if first_start is None or first_end is None:
            continue

        for second in work_experience[index + 1:]:

            second_start = _start_date(second)
            second_end = _end_date(second)

            if second_start is None or second_end is None:
                continue

            # -------------------------------------------------
            # If both records only have year-level precision,
            # do not infer an overlap when they merely share
            # a boundary year.
            # -------------------------------------------------

            if (
                first.date_precision.value == "year"
                and second.date_precision.value == "year"
            ):
                if first_end.year == second_start.year:
                    continue

                if second_end.year == first_start.year:
                    continue

            overlap = (
                first_start <= second_end
                and second_start <= first_end
            )

            if not overlap:
                continue

            # Same-company entries are handled by the duplicate/
            # conflicting checks instead of the generic overlap
            # check.
            if _same_text(first.company, second.company):
                continue

            flags.append(
                FlagResult(
                    flag_type=ResumeFlagType.EMPLOYMENT_DATE_OVERLAP,
                    severity=ResumeFlagSeverity.INFO,
                    title="Potential employment date overlap",
                    description=(
                        f"{first.company} / {first.job_title} and "
                        f"{second.company} / {second.job_title} "
                        "have employment periods that appear to overlap. "
                        "Concurrent employment can be legitimate and "
                        "should be reviewed in context."
                    ),
                    evidence=[
                        _employment_evidence(first),
                        _employment_evidence(second),
                    ],
                )
            )

    return flags


# =========================================================
# 4. Duplicate employment
# =========================================================

def check_duplicate_employment(
    work_experience: list[WorkExperience],
) -> list[FlagResult]:

    flags: list[FlagResult] = []

    for index, first in enumerate(work_experience):

        for second in work_experience[index + 1:]:

            same_company = _same_text(
                first.company,
                second.company,
            )

            same_role = _same_text(
                first.normalized_job_title or first.job_title,
                second.normalized_job_title or second.job_title,
            )

            same_start = (
                first.start_date
                and second.start_date
                and _parse_date(first.start_date)
                == _parse_date(second.start_date)
            )

            same_end = (
                (
                    not first.end_date
                    and not second.end_date
                )
                or (
                    first.end_date
                    and second.end_date
                    and _parse_date(first.end_date, end_of_period=True)
                    == _parse_date(second.end_date, end_of_period=True)
                )
            )

            if not (
                same_company
                and same_role
                and same_start
                and same_end
            ):
                continue

            flags.append(
                FlagResult(
                    flag_type=ResumeFlagType.DUPLICATE_EMPLOYMENT,
                    severity=ResumeFlagSeverity.WARNING,
                    title="Potential duplicate employment entry",
                    description=(
                        f"{first.company} / {first.job_title} "
                        "appears more than once with the same "
                        "employment period."
                    ),
                    evidence=[
                        _employment_evidence(first),
                        _employment_evidence(second),
                    ],
                )
            )

    return flags


# =========================================================
# 5. Conflicting employment dates
# =========================================================

def check_conflicting_employment_dates(
    work_experience: list[WorkExperience],
) -> list[FlagResult]:

    flags: list[FlagResult] = []

    for index, first in enumerate(work_experience):

        for second in work_experience[index + 1:]:

            same_company = _same_text(
                first.company,
                second.company,
            )

            same_role = _same_text(
                first.normalized_job_title or first.job_title,
                second.normalized_job_title or second.job_title,
            )

            if not (same_company and same_role):
                continue

            first_start = _start_date(first)
            second_start = _start_date(second)

            first_end = _end_date(first)
            second_end = _end_date(second)

            if (
                first_start is None
                or second_start is None
                or first_end is None
                or second_end is None
            ):
                continue

            dates_differ = (
                first_start != second_start
                or first_end != second_end
            )

            if not dates_differ:
                continue

            flags.append(
                FlagResult(
                    flag_type=ResumeFlagType.CONFLICTING_EMPLOYMENT_DATES,
                    severity=ResumeFlagSeverity.WARNING,
                    title="Conflicting employment dates",
                    description=(
                        f"{first.company} / {first.job_title} "
                        "appears multiple times with different "
                        "employment dates."
                    ),
                    evidence=[
                        _employment_evidence(first),
                        _employment_evidence(second),
                    ],
                )
            )

    return flags


# =========================================================
# 6. Duplicate education
# =========================================================

def check_duplicate_education(
    education: list[Education],
) -> list[FlagResult]:

    flags: list[FlagResult] = []

    for index, first in enumerate(education):

        for second in education[index + 1:]:

            same_institution = _same_text(
                first.institution,
                second.institution,
            )

            same_degree = _same_text(
                first.degree,
                second.degree,
            )

            same_field = _same_text(
                first.field_of_study,
                second.field_of_study,
            )

            if not same_institution:
                continue

            # If both degree and field exist, both should match.
            # If one/both are unavailable, institution alone is
            # not sufficient evidence of duplication.
            if first.degree and second.degree:
                degree_matches = same_degree
            else:
                degree_matches = True

            if first.field_of_study and second.field_of_study:
                field_matches = same_field
            else:
                field_matches = True

            if not (
                degree_matches
                and field_matches
            ):
                continue

            flags.append(
                FlagResult(
                    flag_type=ResumeFlagType.DUPLICATE_EDUCATION,
                    severity=ResumeFlagSeverity.WARNING,
                    title="Potential duplicate education entry",
                    description=(
                        f"{first.institution} appears multiple times "
                        "with matching education details."
                    ),
                    evidence=[
                        {
                            "institution": first.institution,
                            "degree": first.degree,
                            "field_of_study": first.field_of_study,
                            "start_date": first.start_date,
                            "end_date": first.end_date,
                        },
                        {
                            "institution": second.institution,
                            "degree": second.degree,
                            "field_of_study": second.field_of_study,
                            "start_date": second.start_date,
                            "end_date": second.end_date,
                        },
                    ],
                )
            )

    return flags


# =========================================================
# Main deterministic runner
# =========================================================

def run_deterministic_checks(
    work_experience: list[WorkExperience],
    education: list[Education],
) -> list[FlagResult]:

    flags: list[FlagResult] = []

    flags.extend(
        check_invalid_date_ranges(work_experience)
    )

    flags.extend(
        check_current_employment_dates(work_experience)
    )

    flags.extend(
        check_employment_overlaps(work_experience)
    )

    flags.extend(
        check_duplicate_employment(work_experience)
    )

    flags.extend(
        check_conflicting_employment_dates(work_experience)
    )

    flags.extend(
        check_duplicate_education(education)
    )

    return flags