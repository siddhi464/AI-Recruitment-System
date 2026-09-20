from app.models.resume_flag import ResumeFlagType
from app.schemas.resume import (
    DatePrecision,
    Education,
    WorkExperience,
)
from app.services.consistency.deterministic import (
    run_deterministic_checks,
)


def make_work_experience(
    company: str,
    job_title: str,
    start_date: str | None,
    end_date: str | None,
    *,
    is_current: bool = False,
    normalized_job_title: str | None = None,
    date_precision: DatePrecision = DatePrecision.YEAR,
) -> WorkExperience:
    return WorkExperience(
        company=company,
        job_title=job_title,
        normalized_job_title=normalized_job_title,
        location=None,
        employment_type="unknown",
        start_date=start_date,
        end_date=end_date,
        date_precision=date_precision,
        is_current=is_current,
        description=None,
        responsibilities=[],
        achievements=[],
        skills_used=[],
        technologies=[],
        domains=[],
        seniority_level="unknown",
    )


def make_education(
    institution: str,
    degree: str | None,
    field_of_study: str | None,
) -> Education:
    return Education(
        institution=institution,
        degree=degree,
        field_of_study=field_of_study,
        start_date=None,
        end_date=None,
        grade=None,
    )


# =========================================================
# Valid timeline
# =========================================================

def test_valid_sequential_employment_has_no_flags():
    work_experience = [
        make_work_experience(
            "Vanguard Web Systems",
            "Software Engineer",
            "2014",
            "2017",
        ),
        make_work_experience(
            "Apex Financial Technologies",
            "Senior Backend Engineer",
            "2017",
            "2021",
        ),
        make_work_experience(
            "CloudScale Solutions",
            "Staff Software Engineer",
            "2021",
            None,
            is_current=True,
        ),
    ]

    flags = run_deterministic_checks(
        work_experience=work_experience,
        education=[],
    )

    assert flags == []


# =========================================================
# Invalid date range
# =========================================================

def test_invalid_date_range_is_flagged():
    work_experience = [
        make_work_experience(
            "Example Corp",
            "Software Engineer",
            "2022",
            "2020",
        )
    ]

    flags = run_deterministic_checks(
        work_experience=work_experience,
        education=[],
    )

    assert len(flags) == 1
    assert flags[0].flag_type == ResumeFlagType.INVALID_DATE_RANGE


# =========================================================
# Current employment with end date
# =========================================================

def test_current_employment_with_end_date_is_flagged():
    work_experience = [
        make_work_experience(
            "Example Corp",
            "Software Engineer",
            "2022",
            "2025",
            is_current=True,
        )
    ]

    flags = run_deterministic_checks(
        work_experience=work_experience,
        education=[],
    )

    assert len(flags) == 1
    assert (
        flags[0].flag_type
        == ResumeFlagType.CONFLICTING_EMPLOYMENT_DATES
    )


# =========================================================
# Duplicate employment
# =========================================================

def test_duplicate_employment_is_flagged():
    work_experience = [
        make_work_experience(
            "Example Corp",
            "Software Engineer",
            "2020",
            "2022",
            normalized_job_title="software engineer",
        ),
        make_work_experience(
            "Example Corp",
            "Software Engineer",
            "2020",
            "2022",
            normalized_job_title="software engineer",
        ),
    ]

    flags = run_deterministic_checks(
        work_experience=work_experience,
        education=[],
    )

    assert len(flags) == 1
    assert flags[0].flag_type == ResumeFlagType.DUPLICATE_EMPLOYMENT


# =========================================================
# Conflicting employment dates
# =========================================================

def test_conflicting_employment_dates_are_flagged():
    work_experience = [
        make_work_experience(
            "Example Corp",
            "Software Engineer",
            "2020",
            "2022",
            normalized_job_title="software engineer",
        ),
        make_work_experience(
            "Example Corp",
            "Software Engineer",
            "2021",
            "2023",
            normalized_job_title="software engineer",
        ),
    ]

    flags = run_deterministic_checks(
        work_experience=work_experience,
        education=[],
    )

    assert len(flags) == 1
    assert (
        flags[0].flag_type
        == ResumeFlagType.CONFLICTING_EMPLOYMENT_DATES
    )


# =========================================================
# Genuine employment overlap
# =========================================================

def test_employment_overlap_is_flagged():
    work_experience = [
        make_work_experience(
            "Company A",
            "Software Engineer",
            "2020-01",
            "2022-06",
            date_precision=DatePrecision.MONTH,
        ),
        make_work_experience(
            "Company B",
            "Backend Engineer",
            "2021-01",
            "2023-03",
            date_precision=DatePrecision.MONTH,
        ),
    ]

    flags = run_deterministic_checks(
        work_experience=work_experience,
        education=[],
    )

    assert len(flags) == 1
    assert (
        flags[0].flag_type
        == ResumeFlagType.EMPLOYMENT_DATE_OVERLAP
    )


# =========================================================
# Year-boundary transition should NOT be flagged
# =========================================================

def test_year_boundary_transition_is_not_overlap():
    work_experience = [
        make_work_experience(
            "Company A",
            "Software Engineer",
            "2017",
            "2021",
        ),
        make_work_experience(
            "Company B",
            "Backend Engineer",
            "2021",
            "2024",
        ),
    ]

    flags = run_deterministic_checks(
        work_experience=work_experience,
        education=[],
    )

    assert flags == []


# =========================================================
# Duplicate education
# =========================================================

def test_duplicate_education_is_flagged():
    education = [
        make_education(
            "University of California, Berkeley",
            "B.S.",
            "Computer Science",
        ),
        make_education(
            "University of California, Berkeley",
            "B.S.",
            "Computer Science",
        ),
    ]

    flags = run_deterministic_checks(
        work_experience=[],
        education=education,
    )

    assert len(flags) == 1
    assert flags[0].flag_type == ResumeFlagType.DUPLICATE_EDUCATION