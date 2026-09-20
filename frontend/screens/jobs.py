import streamlit as st

from components.layout import render_page_header, render_section_header
from services.api import get_job, get_jobs, update_job_status
from pathlib import Path



# =========================================================
# Formatting Helpers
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

def _format_employment_type(value):
    if not value:
        return "Not specified"

    return value.replace("_", " ").title()


def _format_experience(experience):
    if not experience:
        return "Not specified"

    minimum = experience.get("minimum_years")
    maximum = experience.get("maximum_years")

    if minimum is not None and maximum is not None:
        return f"{minimum:g} – {maximum:g} years"

    if minimum is not None:
        return f"{minimum:g}+ years"

    if maximum is not None:
        return f"Up to {maximum:g} years"

    return "Not specified"


def _format_status(value):
    if not value:
        return "Not specified"

    return value.replace("_", " ").title()


# =========================================================
# Job List
# =========================================================

def _render_job_card(job):
    job_id = job.get("id")

    title = job.get("title") or "Untitled Position"
    department = job.get("department") or "Department not specified"
    location = job.get("location") or "Location not specified"

    employment_type = _format_employment_type(
        job.get("employment_type")
    )

    experience = _format_experience(
        job.get("experience")
    )

    status = _format_status(
        job.get("status")
    )

    openings = job.get("number_of_openings")

    openings_display = (
        str(openings)
        if openings is not None
        else "Not specified"
    )

    with st.container(
            border=True,
            key=f"job_card_{job_id}",
        ):
        # -------------------------------------------------
        # Header
        # -------------------------------------------------

        header_column, action_column = st.columns([4, 2])

        with header_column:
            st.subheader(title)
            st.caption(department)

        with action_column:

            action_col1, action_col2 = st.columns(2)

            with action_col1:

                if st.button(
                    "View",
                    key=f"view_job_{job_id}",
                    use_container_width=True,
                ):
                    try:
                        with st.spinner("Loading job details..."):
                            job_details = get_job(job_id)

                        st.session_state["selected_job"] = job_details
                        st.rerun()

                    except Exception as error:
                        st.error(
                            "Unable to load job details: "
                            f"{error}"
                        )

            with action_col2:

                if job.get("status") == "draft":

                    if st.button(
                        "Edit Draft",
                        key=f"edit_draft_{job_id}",
                        use_container_width=True,
                    ):
                        try:
                            with st.spinner("Loading draft..."):
                                job_details = get_job(job_id)

                            st.session_state["editing_job"] = job_details
                            st.session_state["active_page"] = "Job Description"

                            st.rerun()

                        except Exception as error:
                            st.error(
                                "Unable to load draft: "
                                f"{error}"
                            )

                elif job.get("status") == "active":

                    if st.button(
                        "Close Job",
                        key=f"close_job_{job_id}",
                        use_container_width=True,
                    ):
                        st.session_state[
                            f"confirm_close_{job_id}"
                        ] = True

                if st.session_state.get(
                    f"confirm_close_{job_id}",
                    False,
                ):
                    st.warning(
                        "Are you sure you want to close this job? "
                        "This action cannot be undone."
                    )

                    confirm_col1, confirm_col2 = st.columns(2)

                    with confirm_col1:
                        if st.button(
                            "Yes, Close Job",
                            key=f"confirm_close_yes_{job_id}",
                            use_container_width=True,
                        ):
                            try:
                                with st.spinner("Closing job..."):
                                    update_job_status(
                                        job_id,
                                        "closed",
                                    )

                                st.session_state.pop(
                                    f"confirm_close_{job_id}",
                                    None,
                                )

                                st.success("Job closed successfully.")
                                st.rerun()

                            except Exception as error:
                                st.error(
                                    f"Unable to close job: {error}"
                                )

                    with confirm_col2:
                        if st.button(
                            "Cancel",
                            key=f"confirm_close_no_{job_id}",
                            use_container_width=True,
                        ):
                            st.session_state.pop(
                                f"confirm_close_{job_id}",
                                None,
                            )
                            st.rerun()
        

        # -------------------------------------------------
        # Job Information
        # -------------------------------------------------

        info_columns = st.columns(5)

        with info_columns[0]:
            st.caption("LOCATION")
            st.write(location)

        with info_columns[1]:
            st.caption("EMPLOYMENT")
            st.write(employment_type)

        with info_columns[2]:
            st.caption("EXPERIENCE")
            st.write(experience)

        with info_columns[3]:
            st.caption("OPENINGS")
            st.write(openings_display)

        with info_columns[4]:
            st.caption("STATUS")
            st.write(status)


# =========================================================
# Job Details
# =========================================================

def _render_job_details(job):
    st.divider()

    render_section_header(
        title="Job Details",
        description="Detailed information for the selected position.",
    )

    # =====================================================
    # Header
    # =====================================================

    title = job.get("title") or "Untitled Position"
    department = (
        job.get("department")
        or "Department not specified"
    )
    status = _format_status(job.get("status"))

    with st.container(border=True):
        title_column, status_column = st.columns([4, 1])

        with title_column:
            st.subheader(title)
            st.caption(department)

        with status_column:
            st.caption("STATUS")
            st.write(status)

    # =====================================================
    # Basic Information
    # =====================================================

    info_columns = st.columns(4)

    with info_columns[0]:
        st.caption("LOCATION")
        st.write(
            job.get("location") or "Not specified"
        )

    with info_columns[1]:
        st.caption("EMPLOYMENT")
        st.write(
            _format_employment_type(
                job.get("employment_type")
            )
        )

    with info_columns[2]:
        st.caption("EXPERIENCE")
        st.write(
            _format_experience(
                job.get("experience")
            )
        )

    with info_columns[3]:
        st.caption("OPENINGS")

        openings = job.get("number_of_openings")

        st.write(
            str(openings)
            if openings is not None
            else "Not specified"
        )

    # =====================================================
    # Description
    # =====================================================

    description = job.get("description")

    if description:
        st.markdown("### Job Description")

        with st.container(border=True):
            st.write(description)

    # =====================================================
    # Skills
    # =====================================================

    skills = job.get("skills", [])

    skill_names = [
        skill.get("name")
        for skill in skills
        if skill.get("name")
    ]

    if skill_names:
        st.markdown("### Skills")

        with st.container(border=True):
            st.write(" · ".join(skill_names))

    # =====================================================
    # Education
    # =====================================================

    education = job.get("education", [])

    if education:
        st.markdown("### Education")

        with st.container(border=True):
            for item in education:
                parts = []

                if item.get("degree"):
                    parts.append(item["degree"])

                if item.get("field_of_study"):
                    parts.append(item["field_of_study"])

                if item.get("minimum_level"):
                    parts.append(
                        f"Minimum level: {item['minimum_level']}"
                    )

                if not parts:
                    continue

                requirement = (
                    "Required"
                    if item.get("required", True)
                    else "Preferred"
                )

                st.write(
                    f"{' — '.join(parts)} ({requirement})"
                )

    # =====================================================
    # Responsibilities
    # =====================================================

    responsibilities = job.get("responsibilities", [])

    responsibility_items = [
        item.get("content")
        for item in responsibilities
        if item.get("content")
    ]

    if responsibility_items:
        st.markdown("### Responsibilities")

        with st.container(border=True):
            for content in responsibility_items:
                st.markdown(f"- {content}")

    # =====================================================
    # Qualifications
    # =====================================================

    qualifications = job.get("qualifications", [])

    qualification_items = [
        item.get("content")
        for item in qualifications
        if item.get("content")
    ]

    if qualification_items:
        st.markdown("### Qualifications")

        with st.container(border=True):
            for content in qualification_items:
                st.markdown(f"- {content}")

    # =====================================================
    # Benefits
    # =====================================================

    benefits = job.get("benefits", [])

    benefit_items = [
        item.get("content")
        for item in benefits
        if item.get("content")
    ]

    if benefit_items:
        st.markdown("### Benefits")

        with st.container(border=True):
            for content in benefit_items:
                st.markdown(f"- {content}")

    # =====================================================
    # Close
    # =====================================================

    st.write("")

    if st.button(
        "Close Job Details",
        key="close_job_details",
    ):
        st.session_state.pop("selected_job", None)
        st.rerun()


# =========================================================
# Main Jobs Screen
# =========================================================

def render_jobs():
    load_css()
    # =====================================================
    # Selected Job State
    # =====================================================

    selected_job = st.session_state.get("selected_job")

    if selected_job:
        render_page_header(
            title="Job Details",
            description=(
                "Review the complete information "
                "for this position."
            ),
            eyebrow="Job Management",
        )

        _render_job_details(selected_job)
        return

    # =====================================================
    # Page Header
    # =====================================================

    render_page_header(
        title="View Jobs",
        description=(
            "View and manage the positions "
            "in your recruitment workspace."
        ),
        eyebrow="Job Management",
    )

    # =====================================================
    # Load Jobs
    # =====================================================

    try:
        with st.spinner("Loading jobs..."):
            jobs = get_jobs()

    except Exception as error:
        st.error(
            "Unable to load jobs from the backend: "
            f"{error}"
        )
        return

    # =====================================================
    # Empty State
    # =====================================================

    if not jobs:
        with st.container(border=True):
            st.subheader("No jobs yet")

            st.write(
                "Create your first job to start building "
                "your recruitment workspace."
            )

            if st.button(
                "Job Description",
                key="jobs_empty_post_job",
                type="primary",
            ):
                st.session_state["active_page"] = "Job Description"
                st.rerun()

        return

    # =====================================================
    # Summary
    # =====================================================

    active_count = sum(
        1
        for job in jobs
        if job.get("status") == "active"
    )

    draft_count = sum(
        1
        for job in jobs
        if job.get("status") == "draft"
    )

    closed_count = sum(
        1 for job in jobs
        if job.get("status") == "closed"
    )
    summary_columns = st.columns(4)

    with summary_columns[0]:
        st.metric("Total Jobs", len(jobs))

    with summary_columns[1]:
        st.metric("Active", active_count)

    with summary_columns[2]:
        st.metric("Drafts", draft_count)

    with summary_columns[3]:
        st.metric("Closed", closed_count)

    st.write("")

    # =====================================================
    # Search and Filter
    # =====================================================

    search_column, filter_column = st.columns([3, 1])

    with search_column:
        search_query = st.text_input(
            "Search jobs",
            placeholder=(
                "Search by title, department or location..."
            ),
            key="jobs_search",
        )

    with filter_column:
        status_filter = st.selectbox(
            "Status",
            options=[
                "All",
                "Active",
                "Draft",
                "Closed",
            ],
            key="jobs_status_filter",
        )

    # =====================================================
    # Apply Filters
    # =====================================================

    filtered_jobs = jobs

    if search_query:
        query = search_query.lower().strip()

        filtered_jobs = [
            job
            for job in filtered_jobs
            if query in (job.get("title") or "").lower()
            or query in (job.get("department") or "").lower()
            or query in (job.get("location") or "").lower()
        ]

    if status_filter != "All":
        status_value = status_filter.lower()

        filtered_jobs = [
            job
            for job in filtered_jobs
            if job.get("status") == status_value
        ]

    # =====================================================
    # Results Header
    # =====================================================

    st.write("")

    render_section_header(
        title="Available Positions",
        description=(
            f"{len(filtered_jobs)} position"
            f"{'s' if len(filtered_jobs) != 1 else ''} "
            "matching the current filters."
        ),
    )

    # =====================================================
    # No Filter Results
    # =====================================================

    if not filtered_jobs:
        with st.container(border=True):
            st.subheader("No matching jobs")

            st.write(
                "Try changing your search or status filter."
            )

        return

    # =====================================================
    # Sort Newest First
    # =====================================================

    sorted_jobs = sorted(
        filtered_jobs,
        key=lambda job: job.get("id", 0),
        reverse=True,
    )

    # =====================================================
    # Render Jobs
    # =====================================================

    for job in sorted_jobs:
        _render_job_card(job)
        st.write("")
