import streamlit as st

from services.api import get_jobs, get_job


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


def render_jobs():

    # =====================================================
    # Page Heading
    # =====================================================

    st.html(
        """
        <div class="section-heading">

            <div class="section-eyebrow">
                JOB MANAGEMENT
            </div>

            <div class="section-title">
                Jobs
            </div>

            <div class="section-description">
                View and manage job descriptions available in the system.
            </div>

        </div>
        """
    )

    # =====================================================
    # Load Jobs
    # =====================================================

    try:

        with st.spinner("Loading jobs..."):

            jobs = get_jobs()

    except Exception as error:

        st.error(
            f"Unable to load jobs from the backend: {error}"
        )

        return

    # =====================================================
    # Empty State
    # =====================================================

    if not jobs:

        st.info(
            "No jobs have been created yet. "
            "Create a job from the Post a Job section."
        )

        return

    # =====================================================
    # Summary
    # =====================================================

    st.html(
        f"""
        <div class="profile-card">

            <div class="profile-card-header">

                <div>
                    <div class="profile-card-title">
                        Available Jobs
                    </div>

                    <div class="profile-card-description">
                        {len(jobs)} job{"s" if len(jobs) != 1 else ""} "
                        currently available in the system.
                    </div>
                </div>

            </div>

        </div>
        """
    )

    st.markdown("")

    # =====================================================
    # Job List
    # =====================================================

    for job in jobs:

        job_id = job.get("id")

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

        status = job.get(
            "status",
            "draft",
        )

        status_display = status.replace(
            "_",
            " ",
        ).title()

        # -------------------------------------------------
        # Job Card
        # -------------------------------------------------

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
                        repeat(4, minmax(0, 1fr));
                    gap: 20px;
                    margin-top: 18px;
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
                            STATUS
                        </div>

                        <div style="margin-top: 5px;">
                            {status_display}
                        </div>
                    </div>

                </div>

            </div>
            """
        )

        if st.button(
            "View Details",
            key=f"view_job_{job_id}",
        ):

            try:

                with st.spinner("Loading job details..."):

                    job_details = get_job(job_id)

                st.session_state["selected_job"] = job_details

            except Exception as error:

                st.error(
                    f"Unable to load job details: {error}"
                )

        st.markdown("")

    # =====================================================
    # Selected Job Details
    # =====================================================

    selected_job = st.session_state.get(
        "selected_job"
    )

    if not selected_job:
        return

    st.divider()

    st.html(
        """
        <div class="section-heading">

            <div class="section-eyebrow">
                JOB DETAILS
            </div>

            <div class="section-title">
                Selected Position
            </div>

        </div>
        """
    )

    # =====================================================
    # Basic Information
    # =====================================================

    st.html(
        f"""
        <div class="profile-card">

            <div class="profile-card-header">

                <div>

                    <div class="profile-card-title">
                        {selected_job.get("title", "Untitled Position")}
                    </div>

                    <div class="profile-card-description">
                        {
                            selected_job.get("department")
                            or "Department not specified"
                        }
                    </div>

                </div>

            </div>

        </div>
        """
    )

    info_col1, info_col2, info_col3 = st.columns(3)

    with info_col1:

        st.markdown("**Location**")

        st.write(
            selected_job.get("location")
            or "Not specified"
        )

    with info_col2:

        st.markdown("**Employment Type**")

        st.write(
            _format_employment_type(
                selected_job.get(
                    "employment_type"
                )
            )
        )

    with info_col3:

        st.markdown("**Experience**")

        st.write(
            _format_experience(
                selected_job.get("experience")
            )
        )

    # =====================================================
    # Description
    # =====================================================

    description = selected_job.get(
        "description"
    )

    if description:

        st.markdown("### Job Description")

        st.write(description)

    # =====================================================
    # Skills
    # =====================================================

    skills = selected_job.get(
        "skills",
        []
    )

    if skills:

        st.markdown("### Skills")

        skill_names = [
            skill.get("name")
            for skill in skills
            if skill.get("name")
        ]

        if skill_names:

            st.write(
                " · ".join(skill_names)
            )

    # =====================================================
    # Education
    # =====================================================

    education = selected_job.get(
        "education",
        []
    )

    if education:

        st.markdown("### Education")

        for item in education:

            parts = []

            if item.get("degree"):
                parts.append(
                    item["degree"]
                )

            if item.get("field_of_study"):
                parts.append(
                    item["field_of_study"]
                )

            if item.get("minimum_level"):
                parts.append(
                    f"Minimum level: "
                    f"{item['minimum_level']}"
                )

            if parts:

                requirement = "Required"

                if not item.get("required", True):
                    requirement = "Preferred"

                st.write(
                    f"{' — '.join(parts)} "
                    f"({requirement})"
                )

    # =====================================================
    # Responsibilities
    # =====================================================

    responsibilities = selected_job.get(
        "responsibilities",
        []
    )

    if responsibilities:

        st.markdown("### Responsibilities")

        for item in responsibilities:

            content = item.get("content")

            if content:
                st.markdown(
                    f"- {content}"
                )

    # =====================================================
    # Qualifications
    # =====================================================

    qualifications = selected_job.get(
        "qualifications",
        []
    )

    if qualifications:

        st.markdown("### Qualifications")

        for item in qualifications:

            content = item.get("content")

            if content:
                st.markdown(
                    f"- {content}"
                )

    # =====================================================
    # Benefits
    # =====================================================

    benefits = selected_job.get(
        "benefits",
        []
    )

    if benefits:

        st.markdown("### Benefits")

        for item in benefits:

            content = item.get("content")

            if content:
                st.markdown(
                    f"- {content}"
                )

    # =====================================================
    # Close Details
    # =====================================================

    if st.button(
        "Close Job Details",
        key="close_job_details",
    ):

        del st.session_state["selected_job"]

        st.rerun()