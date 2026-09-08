import streamlit as st

from services.api import get_jobs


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


def render_dashboard():

    # =====================================================
    # Load Jobs
    # =====================================================

    try:

        jobs = get_jobs()

    except Exception as error:

        st.error(
            f"Unable to load dashboard data: {error}"
        )

        jobs = []

    # =====================================================
    # Calculate Job Metrics
    # =====================================================

    total_jobs = len(jobs)

    active_jobs = [
        job
        for job in jobs
        if job.get("status") == "active"
    ]

    draft_jobs = [
        job
        for job in jobs
        if job.get("status") == "draft"
    ]

    total_openings = sum(
        (
            job.get("number_of_openings") or 0
            for job in jobs
        )
    )

    # =====================================================
    # Hero
    # =====================================================

    st.html(
        """
        <section class="hero">

            <div class="hero-content">

                <div class="hero-copy">

                    <div class="hero-eyebrow">
                        AI RECRUITMENT WORKSPACE
                    </div>

                    <h1>
                        Find the right talent,<br>
                        <span>faster.</span>
                    </h1>

                    <p>
                        An AI-assisted recruitment workspace for understanding
                        candidates, managing job descriptions and supporting
                        better hiring decisions.
                    </p>

                </div>

            </div>

            <div class="hero-line line-one"></div>
            <div class="hero-line line-two"></div>

        </section>
        """
    )

    # =====================================================
    # Dashboard Heading
    # =====================================================

    st.html(
        """
        <div class="section-heading">

            <div class="section-eyebrow">
                RECRUITMENT WORKSPACE
            </div>

            <div class="section-title">
                Dashboard
            </div>

            <div class="section-description">
                A quick overview of your recruitment workspace.
            </div>

        </div>
        """
    )

    # =====================================================
    # Metrics
    # =====================================================

    st.html(
        f"""
        <div class="metrics-grid">

            <div class="metric-card">

                <div class="metric-label">
                    TOTAL JOBS
                </div>

                <div class="metric-value">
                    {total_jobs}
                </div>

                <div class="metric-note">
                    Positions created
                </div>

            </div>


            <div class="metric-card">

                <div class="metric-label">
                    ACTIVE JOBS
                </div>

                <div class="metric-value">
                    {len(active_jobs)}
                </div>

                <div class="metric-note">
                    Currently available
                </div>

            </div>


            <div class="metric-card">

                <div class="metric-label">
                    OPENINGS
                </div>

                <div class="metric-value">
                    {total_openings}
                </div>

                <div class="metric-note">
                    Across all jobs
                </div>

            </div>


            <div class="metric-card">

                <div class="metric-label">
                    DRAFT JOBS
                </div>

                <div class="metric-value">
                    {len(draft_jobs)}
                </div>

                <div class="metric-note">
                    Not yet active
                </div>

            </div>

        </div>
        """
    )

    # =====================================================
    # Main Dashboard Grid
    # =====================================================

    st.html(
        """
        <div class="dashboard-grid">

            <div class="dashboard-card">

                <div class="card-header">

                    <div>

                        <div class="card-title">
                            Recent Jobs
                        </div>

                        <div class="card-description">
                            Recently available positions in the system.
                        </div>

                    </div>

                </div>

            </div>


            <div class="dashboard-card">

                <div class="card-header">

                    <div>

                        <div class="card-title">
                            Resume Intelligence
                        </div>

                        <div class="card-description">
                            Candidate processing and profile activity.
                        </div>

                    </div>

                </div>

                <div class="empty-dashboard">

                    <div class="empty-icon">
                        RI
                    </div>

                    <div class="empty-title">
                        Candidate analytics coming next
                    </div>

                    <div class="empty-description">
                        Resume processing and candidate statistics
                        will appear here once the candidate API
                        is connected.
                    </div>

                </div>

            </div>

        </div>
        """
    )

    # =====================================================
    # Recent Jobs
    # =====================================================

    if jobs:

        st.html(
            """
            <div style="margin-top: 14px;">
            """
        )

        # Show newest jobs first if IDs are available.
        # Otherwise preserve backend ordering.
        sorted_jobs = sorted(
            jobs,
            key=lambda job: job.get("id", 0),
            reverse=True,
        )

        for job in sorted_jobs[:5]:

            title = job.get(
                "title",
                "Untitled Position",
            )

            department = job.get(
                "department"
            ) or "Department not specified"

            location = job.get(
                "location"
            ) or "Location not specified"

            employment_type = _format_employment_type(
                job.get("employment_type")
            )

            experience = _format_experience(
                job.get("experience")
            )

            status = _format_status(
                job.get("status", "draft")
            )

            openings = job.get(
                "number_of_openings"
            )

            openings_display = (
                str(openings)
                if openings is not None
                else "Not specified"
            )

            st.html(
                f"""
                <div class="profile-card">

                    <div class="profile-card-header">

                        <div style="flex: 1;">

                            <div class="profile-card-title">
                                {title}
                            </div>

                            <div class="profile-card-description">
                                {department}
                            </div>

                        </div>

                    </div>

                    <div style="
                        display: grid;
                        grid-template-columns:
                            repeat(5, minmax(0, 1fr));
                        gap: 18px;
                        margin-top: 4px;
                    ">

                        <div>

                            <div class="section-eyebrow">
                                LOCATION
                            </div>

                            <div style="margin-top: 5px;">
                                {location}
                            </div>

                        </div>


                        <div>

                            <div class="section-eyebrow">
                                EMPLOYMENT
                            </div>

                            <div style="margin-top: 5px;">
                                {employment_type}
                            </div>

                        </div>


                        <div>

                            <div class="section-eyebrow">
                                EXPERIENCE
                            </div>

                            <div style="margin-top: 5px;">
                                {experience}
                            </div>

                        </div>


                        <div>

                            <div class="section-eyebrow">
                                OPENINGS
                            </div>

                            <div style="margin-top: 5px;">
                                {openings_display}
                            </div>

                        </div>


                        <div>

                            <div class="section-eyebrow">
                                STATUS
                            </div>

                            <div style="margin-top: 5px;">
                                {status}
                            </div>

                        </div>

                    </div>

                </div>
                """
            )

        st.html(
            """
            </div>
            """
        )

    else:

        st.html(
            """
            <div class="dashboard-card"
                 style="margin-top: 14px;">

                <div class="empty-dashboard">

                    <div class="empty-icon">
                        JOB
                    </div>

                    <div class="empty-title">
                        No jobs yet
                    </div>

                    <div class="empty-description">
                        Create your first job from the
                        Post a Job section.
                    </div>

                </div>

            </div>
            """
        )