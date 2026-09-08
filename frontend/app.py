import streamlit as st

from pages.dashboard import render_dashboard
from pages.post_job import render_post_job
from pages.jobs import render_jobs

from services.api import (
    upload_resume,
    process_resume,
    get_resume_profile,
    create_job,
    get_jobs,
    get_job,
)

st.set_page_config(
    page_title="Custom AI Recruitment System",
    page_icon="✦",
    layout="wide",
    initial_sidebar_state="collapsed",
)


def load_css():

    with open(
        "styles/main.css",
        "r",
        encoding="utf-8",
    ) as file:

        st.markdown(
            f"<style>{file.read()}</style>",
            unsafe_allow_html=True,
        )


load_css()


# =========================================================
# Navigation
# =========================================================


if "active_page" not in st.session_state:
    st.session_state["active_page"] = "Dashboard"


# st.html(
#     """
#     <div class="top-nav">

#         <div class="brand">

#             <div class="brand-logo">
#                 <span>✦</span>
#             </div>

#             <div class="brand-text">

#                 <div class="brand-title">
#                     Custom AI
#                 </div>

#                 <div class="brand-subtitle">
#                     Recruiting System
#                 </div>

#             </div>

#         </div>

#         <div class="nav-links">

#             <div class="nav-item">
#                 Dashboard
#             </div>

#             <div class="nav-item">
#                 Post a Job
#             </div>

#             <div class="nav-item">
#                 Jobs
#             </div>

#             <div class="nav-item">
#                 Candidates
#             </div>

#             <div class="nav-item">
#                 Job Matching
#             </div>

#             <div class="nav-item">
#                 Rankings
#             </div>

#         </div>

#         <div class="profile-area">

#             <div class="profile-avatar">
#                 S
#             </div>

#             <span>
#                 Profile
#             </span>

#         </div>

#     </div>
#     """
# )


# =========================================================
# Actual Streamlit Navigation
# =========================================================

nav_col1, nav_col2, nav_col3, nav_col4, nav_col5, nav_col6 = st.columns(
    [1, 1, 1, 1, 1, 1],
    gap="small",
)


with nav_col1:

    if st.button(
        "Dashboard",
        key="nav_dashboard",
        use_container_width=True,
    ):
        st.session_state["active_page"] = "Dashboard"


with nav_col2:

    if st.button(
        "Post a Job",
        key="nav_post_job",
        use_container_width=True,
    ):
        st.session_state["active_page"] = "Post a Job"


with nav_col3:

    if st.button(
        "Jobs",
        key="nav_jobs",
        use_container_width=True,
    ):
        st.session_state["active_page"] = "Jobs"


with nav_col4:

    if st.button(
        "Candidates",
        key="nav_candidates",
        use_container_width=True,
    ):
        st.session_state["active_page"] = "Candidates"


with nav_col5:

    if st.button(
        "Job Matching",
        key="nav_matching",
        use_container_width=True,
    ):
        st.session_state["active_page"] = "Job Matching"


with nav_col6:

    if st.button(
        "Rankings",
        key="nav_rankings",
        use_container_width=True,
    ):
        st.session_state["active_page"] = "Rankings"


# =========================================================
# Page Rendering
# =========================================================

active_page = st.session_state["active_page"]


if active_page == "Dashboard":

    render_dashboard()


elif active_page == "Post a Job":

    render_post_job()


elif active_page == "Jobs":

    render_jobs()


elif active_page == "Candidates":

    st.info(
        "Candidate management will be added later."
    )


elif active_page == "Job Matching":

    st.info(
        "Job matching will be added after job and candidate workflows are complete."
    )


elif active_page == "Rankings":

    st.info(
        "Candidate rankings will be added later."
    )


# =========================================================
# Footer
# =========================================================

st.html(
    """
    <div class="footer">

        <span>
            Custom AI Recruiting System
        </span>

        <span>
            Recruitment Workspace
        </span>

    </div>
    """
)

# ---------------------------------------------------------
# Post a Job
# ---------------------------------------------------------

st.html(
    """
    <div class="section-heading">
        <div class="section-eyebrow">JOB MANAGEMENT</div>
        <div class="section-title">Post a Job</div>
        <div class="section-description">
            Create a job manually and define the requirements recruiters
            want to use for candidate matching.
        </div>
    </div>
    """
)

with st.form("manual_job_form"):

    # -----------------------------------------------------
    # Basic Job Information
    # -----------------------------------------------------

    st.html(
        """
        <div class="profile-card">
            <div class="profile-card-header">
                <div>
                    <div class="profile-card-title">
                        Job Details
                    </div>
                    <div class="profile-card-description">
                        Basic information about the position.
                        Fields are optional unless required by the system.
                    </div>
                </div>
            </div>
        </div>
        """
    )

    col1, col2 = st.columns(2)

    with col1:

        job_title = st.text_input(
            "Job Title",
            placeholder="e.g. Backend Engineer",
        )

        department = st.text_input(
            "Department",
            placeholder="e.g. Engineering",
        )

        location = st.text_input(
            "Location",
            placeholder="e.g. Pune / Remote",
        )

        employment_type = st.selectbox(
            "Employment Type",
            [
                "Not specified",
                "Full Time",
                "Part Time",
                "Contract",
                "Internship",
                "Temporary",
                "Freelance",
            ],
        )

    with col2:

        min_experience = st.number_input(
            "Minimum Experience (years)",
            min_value=0.0,
            step=0.5,
            value=0.0,
        )

        max_experience = st.number_input(
            "Maximum Experience (years)",
            min_value=0.0,
            step=0.5,
            value=0.0,
        )

        number_of_openings = st.number_input(
            "Number of Openings",
            min_value=0,
            step=1,
            value=0,
        )

    description = st.text_area(
        "Job Description",
        placeholder=(
            "Describe the role, team, responsibilities, "
            "and anything else relevant to the position."
        ),
        height=160,
    )

    # -----------------------------------------------------
    # Salary
    # -----------------------------------------------------

    st.markdown("### Compensation")

    salary_col1, salary_col2, salary_col3 = st.columns(3)

    with salary_col1:

        salary_min = st.number_input(
            "Minimum Salary",
            min_value=0.0,
            step=10000.0,
            value=0.0,
        )

    with salary_col2:

        salary_max = st.number_input(
            "Maximum Salary",
            min_value=0.0,
            step=10000.0,
            value=0.0,
        )

    with salary_col3:

        salary_currency = st.selectbox(
            "Currency",
            [
                "Not specified",
                "INR",
                "USD",
                "EUR",
                "GBP",
            ],
        )

    work_authorization = st.text_input(
        "Work Authorization",
        placeholder="e.g. Indian work authorization required",
    )

    # -----------------------------------------------------
    # Skills
    # -----------------------------------------------------

    st.markdown("### Skills")

    skills_input = st.text_area(
        "Required / Preferred Skills",
        placeholder=(
            "Enter skills separated by commas.\n"
            "Example: Python, FastAPI, PostgreSQL, Docker"
        ),
        height=100,
    )

    # -----------------------------------------------------
    # Education
    # -----------------------------------------------------

    st.markdown("### Education")

    education_degree = st.text_input(
        "Degree",
        placeholder="e.g. Bachelor's degree",
    )

    education_field = st.text_input(
        "Field of Study",
        placeholder="e.g. Computer Science",
    )

    education_level = st.text_input(
        "Minimum Education Level",
        placeholder="e.g. Bachelor's",
    )

    education_required = st.checkbox(
        "Education requirement is mandatory",
        value=True,
    )

    # -----------------------------------------------------
    # Responsibilities
    # -----------------------------------------------------

    st.markdown("### Responsibilities")

    responsibilities_input = st.text_area(
        "Responsibilities",
        placeholder=(
            "Enter one responsibility per line.\n"
            "Example:\n"
            "Develop and maintain REST APIs.\n"
            "Work with PostgreSQL databases."
        ),
        height=130,
    )

    # -----------------------------------------------------
    # Qualifications
    # -----------------------------------------------------

    st.markdown("### Qualifications")

    qualifications_input = st.text_area(
        "Qualifications",
        placeholder=(
            "Enter one qualification per line.\n"
            "Example:\n"
            "2+ years of backend development experience.\n"
            "Experience with FastAPI."
        ),
        height=130,
    )

    # -----------------------------------------------------
    # Benefits
    # -----------------------------------------------------

    st.markdown("### Benefits")

    benefits_input = st.text_area(
        "Benefits",
        placeholder=(
            "Enter one benefit per line.\n"
            "Example:\n"
            "Flexible working hours.\n"
            "Health insurance."
        ),
        height=100,
    )

    # -----------------------------------------------------
    # Submit
    # -----------------------------------------------------

    submitted = st.form_submit_button(
        "Create Job",
        type="primary",
        use_container_width=True,
    )

    if submitted:

        if not job_title.strip():

            st.error(
                "Job title is required."
            )

        else:

            # -------------------------------------------------
            # Convert optional values
            # -------------------------------------------------

            employment_value = (
                None
                if employment_type == "Not specified"
                else employment_type.lower().replace(" ", "_")
            )

            experience_data = {
                "minimum_years": (
                    min_experience
                    if min_experience > 0
                    else None
                ),
                "maximum_years": (
                    max_experience
                    if max_experience > 0
                    else None
                ),
            }

            salary_data = {
                "minimum": (
                    salary_min
                    if salary_min > 0
                    else None
                ),
                "maximum": (
                    salary_max
                    if salary_max > 0
                    else None
                ),
                "currency": (
                    None
                    if salary_currency == "Not specified"
                    else salary_currency
                ),
            }

            # -------------------------------------------------
            # Skills
            # -------------------------------------------------

            skills = []

            for skill in skills_input.split(","):

                skill = skill.strip()

                if skill:

                    skills.append(
                        {
                            "name": skill,
                            "normalized_name": skill.lower(),
                            "requirement_type": "required",
                            "importance": None,
                        }
                    )

            # -------------------------------------------------
            # Education
            # -------------------------------------------------

            education = []

            if (
                education_degree.strip()
                or education_field.strip()
                or education_level.strip()
            ):

                education.append(
                    {
                        "degree": (
                            education_degree.strip()
                            or None
                        ),
                        "field_of_study": (
                            education_field.strip()
                            or None
                        ),
                        "minimum_level": (
                            education_level.strip()
                            or None
                        ),
                        "required": education_required,
                    }
                )

            # -------------------------------------------------
            # Responsibilities
            # -------------------------------------------------

            responsibilities = []

            for item in responsibilities_input.splitlines():

                item = item.strip()

                if item:

                    responsibilities.append(
                        {
                            "content": item,
                            "required": True,
                        }
                    )

            # -------------------------------------------------
            # Qualifications
            # -------------------------------------------------

            qualifications = []

            for item in qualifications_input.splitlines():

                item = item.strip()

                if item:

                    qualifications.append(
                        {
                            "content": item,
                            "required": True,
                        }
                    )

            # -------------------------------------------------
            # Benefits
            # -------------------------------------------------

            benefits = []

            for item in benefits_input.splitlines():

                item = item.strip()

                if item:

                    benefits.append(
                        {
                            "content": item,
                            "required": False,
                        }
                    )

            # -------------------------------------------------
            # Final payload
            # -------------------------------------------------

            job_payload = {
                "title": job_title.strip(),
                "department": department.strip() or None,
                "location": location.strip() or None,
                "employment_type": employment_value,
                "experience": experience_data,
                "salary": salary_data,
                "work_authorization": (
                    work_authorization.strip()
                    or None
                ),
                "number_of_openings": (
                    number_of_openings
                    if number_of_openings > 0
                    else None
                ),
                "description": (
                    description.strip()
                    or None
                ),
                "skills": skills,
                "education": education,
                "responsibilities": responsibilities,
                "qualifications": qualifications,
                "benefits": benefits,
            }

            # -------------------------------------------------
            # API request
            # -------------------------------------------------

            try:

                with st.spinner("Creating job..."):

                    result = create_job(
                        job_payload
                    )

                st.success(
                    f"Job '{result.get('title', job_title)}' "
                    "created successfully."
                )

                st.session_state["created_job"] = result

            except Exception as error:

                st.error(
                    f"Unable to create job: {error}"
                )