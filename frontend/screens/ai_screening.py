import streamlit as st

from services.api import get_jobs, get_job_matches
from pathlib import Path

# =========================================================
# Helpers
# =========================================================
def load_css():
    css_path = (
        Path(__file__).resolve().parent.parent
        / "styles"
        / "main.css"
    )

    with open(css_path, "r", encoding="utf-8") as f:
        css = f.read()

    st.markdown(
        f"<style>{css}</style>",
        unsafe_allow_html=True,
    )

def _format_job_label(job):
    title = job.get("title") or "Untitled Job"
    location = job.get("location") or "Location not specified"

    return f"{title} — {location}"


def _format_percentage(value):
    if value is None:
        return "N/A"

    return f"{value * 100:.0f}%"


def _status_label(value):
    if not value:
        return "Unknown"

    return str(value).replace("_", " ").title()


def _status_icon(value):
    if value is True:
        return "✓"

    if value is False:
        return "✕"

    return "—"


def _render_skill_summary(skills):
    matched = skills.get("matched_count", 0)
    missing_required = skills.get("missing_required_count", 0)

    st.write(f"**Skills:** {matched} matched")

    if missing_required == 0:
        st.caption("No missing required skills")
    else:
        st.caption(
            f"{missing_required} required skill(s) missing"
        )


def _render_experience_summary(experience):
    status = experience.get("status", "UNKNOWN")
    candidate_years = experience.get("candidate_years")
    minimum_years = experience.get("required_minimum_years")

    if (
        candidate_years is not None
        and minimum_years is not None
    ):
        st.write(
            f"**Experience:** {candidate_years:g} years"
        )

    st.caption(
        _status_label(status)
    )


def _render_education_summary(education):
    matched = education.get("matched_count", 0)
    missing = education.get("missing_required_count", 0)

    st.write(
        f"**Education:** {matched} requirement(s) matched"
    )

    if missing > 0:
        st.caption(
            f"{missing} required requirement(s) missing"
        )
    else:
        st.caption("No missing required requirements")


def _render_location_summary(location):
    status = location.get("status", "UNKNOWN")

    st.write(
        f"**Location:** {_status_label(status)}"
    )


# =========================================================
# Detailed Match Sections
# =========================================================

def _render_skill_details(skills):
    st.markdown("#### Skills")

    required_skills = skills.get("required", [])
    preferred_skills = skills.get("preferred", [])

    if required_skills:
        st.write("**Required skills**")

        for skill in required_skills:
            icon = _status_icon(skill.get("matched"))
            name = skill.get("name", "Unknown skill")

            details = []

            candidate_skill = skill.get("candidate_skill")
            if candidate_skill:
                details.append(
                    f"Candidate: {candidate_skill}"
                )

            years = skill.get("years_of_experience")
            if years is not None:
                details.append(
                    f"{years:g} yrs"
                )

            proficiency = skill.get("proficiency")
            if proficiency:
                details.append(
                    f"Proficiency: {proficiency}"
                )

            if details:
                st.write(
                    f"{icon} **{name}** — "
                    + " · ".join(details)
                )
            else:
                st.write(
                    f"{icon} **{name}**"
                )

    else:
        st.caption("No required skills specified.")

    if preferred_skills:
        st.write("**Preferred skills**")

        for skill in preferred_skills:
            icon = _status_icon(skill.get("matched"))
            name = skill.get("name", "Unknown skill")

            details = []

            candidate_skill = skill.get("candidate_skill")
            if candidate_skill:
                details.append(
                    f"Candidate: {candidate_skill}"
                )

            years = skill.get("years_of_experience")
            if years is not None:
                details.append(
                    f"{years:g} yrs"
                )

            if details:
                st.write(
                    f"{icon} **{name}** — "
                    + " · ".join(details)
                )
            else:
                st.write(
                    f"{icon} **{name}**"
                )

    else:
        st.caption("No preferred skills specified.")


def _render_experience_details(experience):
    st.markdown("#### Experience")

    required_minimum = experience.get(
        "required_minimum_years"
    )

    required_maximum = experience.get(
        "required_maximum_years"
    )

    candidate_years = experience.get(
        "candidate_years"
    )

    status = experience.get(
        "status",
        "UNKNOWN",
    )

    col1, col2, col3 = st.columns(3)

    with col1:
        if candidate_years is not None:
            st.metric(
                "Candidate experience",
                f"{candidate_years:g} yrs",
            )
        else:
            st.metric(
                "Candidate experience",
                "N/A",
            )

    with col2:
        if required_minimum is not None:
            st.metric(
                "Minimum required",
                f"{required_minimum:g} yrs",
            )
        else:
            st.metric(
                "Minimum required",
                "N/A",
            )

    with col3:
        if required_maximum is not None:
            st.metric(
                "Maximum required",
                f"{required_maximum:g} yrs",
            )
        else:
            st.metric(
                "Maximum required",
                "N/A",
            )

    st.write(
        f"**Assessment:** {_status_label(status)}"
    )


def _render_education_details(education):
    st.markdown("#### Education")

    requirements = education.get(
        "requirements",
        [],
    )

    if not requirements:
        st.caption(
            "No education requirements specified."
        )
        return

    for requirement in requirements:
        status = requirement.get(
            "status",
            "UNKNOWN",
        )

        icon = "✓" if status.upper() == "MATCHED" else (
            "✕" if status.upper() == "MISSING" else "—"
        )

        requirement_text = (
            requirement.get("requirement")
            or "Education requirement"
        )

        candidate_degree = requirement.get(
            "candidate_degree"
        )

        field_of_study = requirement.get(
            "candidate_field_of_study"
        )

        details = []

        if candidate_degree:
            details.append(
                f"Degree: {candidate_degree}"
            )

        if field_of_study:
            details.append(
                f"Field: {field_of_study}"
            )

        if details:
            st.write(
                f"{icon} **{requirement_text}** — "
                + " · ".join(details)
            )
        else:
            st.write(
                f"{icon} **{requirement_text}**"
            )


def _render_location_details(location):
    st.markdown("#### Location")

    col1, col2 = st.columns(2)

    with col1:
        st.write("**Job location**")
        st.write(
            location.get("job_location")
            or "Not specified"
        )

    with col2:
        st.write("**Candidate location**")
        st.write(
            location.get("candidate_location")
            or "Not specified"
        )

    st.write(
        f"**Assessment:** "
        f"{_status_label(location.get('status'))}"
    )


def _render_match_details(match):
    st.markdown("### Match Details")

    # -----------------------------------------------------
    # Basic information
    # -----------------------------------------------------

    col1, col2, col3 = st.columns(3)

    with col1:
        st.metric(
            "Semantic similarity",
            _format_percentage(
                match.get("semantic_similarity")
            ),
        )

    with col2:
        st.metric(
            "Application status",
            _status_label(
                match.get("application_status")
            ),
        )

    with col3:
        st.metric(
            "Resume ID",
            match.get("resume_id", "N/A"),
        )

    st.divider()

    # -----------------------------------------------------
    # Matching dimensions
    # -----------------------------------------------------

    _render_skill_details(
        match.get("skills", {})
    )

    st.divider()

    _render_experience_details(
        match.get("experience", {})
    )

    st.divider()

    _render_education_details(
        match.get("education", {})
    )

    st.divider()

    _render_location_details(
        match.get("location", {})
    )


# =========================================================
# Candidate Card
# =========================================================

def _render_candidate_card(match, index):
    candidate_name = (
        match.get("candidate_name")
        or "Unnamed candidate"
    )

    application_status = _status_label(
        match.get("application_status")
    )

    semantic_similarity = _format_percentage(
        match.get("semantic_similarity")
    )

    skills = match.get("skills", {})
    experience = match.get("experience", {})
    education = match.get("education", {})

    st.subheader(candidate_name)

    st.caption(
        f"Application #{match.get('application_id', 'N/A')} "
        f"· Resume #{match.get('resume_id', 'N/A')}"
    )

    # -----------------------------------------------------
    # Summary metrics
    # -----------------------------------------------------

    col1, col2, col3, col4 = st.columns(4)

    with col1:
        st.metric(
            "Semantic similarity",
            semantic_similarity,
        )

    with col2:
        st.metric(
            "Skills matched",
            skills.get("matched_count", 0),
        )

    with col3:
        st.metric(
            "Required skills missing",
            skills.get(
                "missing_required_count",
                0,
            ),
        )

    with col4:
        st.metric(
            "Application",
            application_status,
        )

    # -----------------------------------------------------
    # Short assessment
    # -----------------------------------------------------

    summary_col1, summary_col2, summary_col3 = st.columns(3)

    with summary_col1:
        _render_experience_summary(
            experience
        )

    with summary_col2:
        _render_education_summary(
            education
        )

    with summary_col3:
        _render_location_summary(
            match.get("location", {})
        )

    # -----------------------------------------------------
    # Detailed analysis
    # -----------------------------------------------------

    with st.expander("View Match Details"):
        _render_match_details(match)


# =========================================================
# Main Screen
# =========================================================

def render_ai_screening():
    load_css()

    st.title("AI Screening")

    st.caption(
        "Review AI-assisted candidate matching "
        "for a selected job."
    )

    st.info(
        "AI screening results are advisory only. "
        "Recruiters should review the underlying "
        "candidate information before making decisions."
    )

    # -----------------------------------------------------
    # Load jobs
    # -----------------------------------------------------

    try:
        jobs = get_jobs()

    except Exception as exc:
        st.error(
            f"Unable to load jobs: {exc}"
        )
        return

    if not jobs:
        st.warning(
            "No jobs are available. "
            "Create a job before running candidate screening."
        )
        return

    # -----------------------------------------------------
    # Job selection
    # -----------------------------------------------------

    job_options = {
        _format_job_label(job): job
        for job in jobs
    }

    selected_label = st.selectbox(
        "Select job",
        options=list(job_options.keys()),
    )

    selected_job = job_options[selected_label]
    selected_job_id = selected_job["id"]

    # -----------------------------------------------------
    # Analyze
    # -----------------------------------------------------

    if st.button(
        "Analyze Candidates",
        type="primary",
    ):
        with st.spinner(
            "Analyzing candidates..."
        ):
            try:
                results = get_job_matches(
                    selected_job_id
                )

                st.session_state[
                    "ai_screening_results"
                ] = results

                st.session_state[
                    "ai_screening_job_id"
                ] = selected_job_id

            except Exception as exc:
                st.error(
                    f"Unable to analyze candidates: {exc}"
                )

                return

    # -----------------------------------------------------
    # Retrieve stored results
    # -----------------------------------------------------

    results = st.session_state.get(
        "ai_screening_results"
    )

    stored_job_id = st.session_state.get(
        "ai_screening_job_id"
    )

    # Don't show results from another job
    # if the recruiter changes the dropdown.
    if (
        results is None
        or stored_job_id != selected_job_id
    ):
        st.divider()

        st.caption(
            "Select a job and click "
            "**Analyze Candidates** to view matching results."
        )

        return

    # -----------------------------------------------------
    # Results header
    # -----------------------------------------------------

    st.divider()

    st.subheader(
        results.get(
            "job_title",
            "Candidate Analysis",
        )
    )

    total_applicants = results.get(
        "total_applicants",
        0,
    )

    matches = results.get(
        "matches",
        [],
    )

    metric_col1, metric_col2 = st.columns(2)

    with metric_col1:
        st.metric(
            "Applicants",
            total_applicants,
        )

    with metric_col2:
        st.metric(
            "Analyzed",
            len(matches),
        )

    if not matches:
        st.info(
            "No candidates are currently associated "
            "with this job."
        )

        return

    st.divider()

    st.subheader("Candidate Analysis")

    st.caption(
        "Select a candidate's details to review "
        "the full matching analysis."
    )

    # -----------------------------------------------------
    # Candidate cards
    # -----------------------------------------------------

    for index, match in enumerate(matches):

        _render_candidate_card(
            match,
            index,
        )

        if index < len(matches) - 1:
            st.divider()