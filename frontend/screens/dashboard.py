import streamlit as st

from components.layout import render_page_header, render_section_header
from services.api import get_jobs

from pathlib import Path

from components.layout import render_page_header, render_section_header
from services.api import get_jobs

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
# Dashboard
# =========================================================

def render_dashboard():
    load_css()
    # =====================================================
    # Load Jobs
    # =====================================================

    try:
        jobs = get_jobs()
    except Exception as error:
        st.error(f"Unable to load dashboard data: {error}")
        jobs = []

    # =====================================================
    # Calculate Metrics
    # =====================================================

    total_jobs = len(jobs)

    active_jobs = [
        job for job in jobs
        if job.get("status") == "active"
    ]

    draft_jobs = [
        job for job in jobs
        if job.get("status") == "draft"
    ]

    # open_positions = sum(
    #     job.get("number_of_openings") or 0
    #     for job in jobs
    #     if job.get("status") == "active"
    # )


    # =====================================================
    # Page Header
    # =====================================================

    render_page_header(
        title="Dashboard",
        description="Overview of your recruitment workspace.",
        eyebrow="Recruitment Workspace",
    )

    # =====================================================
    # Quick Action
    # =====================================================

    if st.button(
        "＋ Job Description",
        key="dashboard_post_job",
        type="primary",

    ):
        st.session_state["active_page"] = "Job Description"
        st.rerun()

    st.write("")

    # =====================================================
    # Metrics
    # =====================================================

    metric_columns = st.columns(3)

    with metric_columns[0]:
        st.metric(
            label="Total Jobs",
            value=total_jobs,
            help="Total number of jobs created.",
        )

    with metric_columns[1]:
        st.metric(
            label="Active Jobs",
            value=len(active_jobs),
            help="Jobs currently marked as active.",
        )

    # with metric_columns[2]:
    #     st.metric(
    #         label="Openings",
    #         value=total_openings,
    #         help="Total openings across all jobs.",
    #     )

    with metric_columns[2]:
        st.metric(
            label="Draft Jobs",
            value=len(draft_jobs),
            help="Jobs that have not yet been activated.",
        )

    st.write("")

    # =====================================================
    # Main Dashboard Layout
    # =====================================================

    left_column, right_column = st.columns(
        [2, 1],
        gap="large",
    )

    # =====================================================
    # Recent Jobs
    # =====================================================

    with left_column:
        render_section_header(
            title="Recent Jobs",
            description="Recently created positions in your workspace.",
        )

        if jobs:
            sorted_jobs = sorted(
                jobs,
                key=lambda job: job.get("id", 0),
                reverse=True,
            )

            for job in sorted_jobs[:5]:
                title = job.get("title") or "Untitled Position"
                department = (
                    job.get("department")
                    or "Department not specified"
                )
                location = (
                    job.get("location")
                    or "Location not specified"
                )
                employment_type = _format_employment_type(
                    job.get("employment_type")
                )
                experience = _format_experience(
                    job.get("experience")
                )
                status = _format_status(
                    job.get("status")
                )

                # openings = job.get("number_of_openings")
                # openings_display = (
                #     str(openings)
                #     if openings is not None
                #     else "Not specified"
                # )

                with st.container(
                    border=True,
                    key=f"job_card_{job.get('id')}",
                ):
                    header_column, status_column = st.columns([4, 1])

                    with header_column:
                        st.subheader(title)
                        st.caption(department)

                    with status_column:
                        st.caption("STATUS")
                        st.write(status)

                    detail_columns = st.columns(3)

                    with detail_columns[0]:
                        st.caption("LOCATION")
                        st.write(location)

                    with detail_columns[1]:
                        st.caption("EMPLOYMENT")
                        st.write(employment_type)

                    with detail_columns[2]:
                        st.caption("EXPERIENCE")
                        st.write(experience)

                    # with detail_columns[3]:
                    #     st.caption("OPENINGS")
                    #     st.write(openings_display)

        else:
            with st.container(border=True):
                st.subheader("No jobs yet")

                st.write(
                    "Create your first job to start building "
                    "your recruitment workspace."
                )

                if st.button(
                    "Create your first job",
                    key="dashboard_create_first_job",
                ):
                    st.session_state["active_page"] = "Job Description"
                    st.rerun()

    # =====================================================
    # Resume Intelligence
    # =====================================================

    with right_column:
        render_section_header(
            title="Resume Intelligence",
            description="Candidate processing and profile activity.",
        )

        with st.container(border=True):
            st.subheader("Candidate analytics")

            st.write(
                "Resume processing, candidate profiles and "
                "matching insights can be discovered. "
            )

            # st.caption("Next module")
        
        with st.container(border=True):
                    st.subheader("AI Warning")
        
                    st.write(
                        "All AI-generated outputs are advisory only"
                        "and must be reviewed by a qualified human."
                        "The system does not make, recommend, or "
                        "execute automatic decisions."
                    )
        

    # =====================================================
    # Quick Actions
    # =====================================================

    st.write("")

    render_section_header(
        title="Quick Actions",
        description=(
            "Common actions for managing your recruitment workspace."
        ),
    )

    action_columns = st.columns(3)

    with action_columns[0]:
        with st.container(border=True):
            st.subheader("Job Description")

            st.write(
                "Create a new position manually or "
                "upload a job description."
            )

            if st.button(
                "Create Job",
                key="dashboard_action_post_job",
                use_container_width=True,
            ):
                st.session_state["active_page"] = "Job Description"
                st.rerun()

    with action_columns[1]:
        with st.container(border=True):
            st.subheader("View Jobs")

            st.write(
                "Browse and manage the positions "
                "already created in your workspace."
            )

            if st.button(
                "View Jobs",
                key="dashboard_action_jobs",
                use_container_width=True,
            ):
                st.session_state["active_page"] = "View Jobs"
                st.rerun()

    with action_columns[2]:
        with st.container(border=True):
            st.subheader("Resume Intelligence")

            st.write(
                "Process resumes and build structured "
                "candidate profiles."
            )

            if st.button(
                    "Upload Job Description",
                    key="dashboard_action_screening",
                    use_container_width=True,
                ):
                    st.session_state["active_page"] = "AI Screening"
                    st.rerun()

    # =====================================================
    # Responsible AI Notice
    # =====================================================

    st.write("")

    with st.container(border=True):
        st.caption("RESPONSIBLE AI")

        st.write(
            "AI-generated summaries, insights and recommendations "
            "are advisory only. Recruiters should review outputs "
            "and make final hiring decisions."
        )
