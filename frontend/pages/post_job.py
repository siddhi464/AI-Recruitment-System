import requests

import streamlit as st

from services.api import (
    extract_job_description,
    confirm_job,
)


def render_post_job():

    st.html(
        """
        <div class="section-heading">

            <div class="section-eyebrow">
                JOB MANAGEMENT
            </div>

            <div class="section-title">
                Post a Job
            </div>

            <div class="section-description">
                Create a job manually or upload a job description
                for AI-assisted extraction.
            </div>

        </div>
        """
    )

    tab_upload, tab_manual = st.tabs(
        [
            "Upload Job Description",
            "Enter Manually",
        ]
    )

    # =====================================================
    # Upload Job Description
    # =====================================================

    with tab_upload:

        st.html(
            """
            <div class="profile-card">

                <div class="profile-card-header">

                    <div>
                        <div class="profile-card-title">
                            Upload Job Description
                        </div>

                        <div class="profile-card-description">
                            Upload a PDF or DOCX file. The system will
                            extract the available job information for
                            you to review before saving.
                        </div>
                    </div>

                </div>

            </div>
            """
        )

        uploaded_file = st.file_uploader(
            "Upload job description",
            type=["pdf", "docx"],
            key="job_description_upload",
        )

        if uploaded_file:

            st.write(
                f"Selected: **{uploaded_file.name}**"
            )

            if st.button(
                "Extract Job Information",
                type="primary",
                key="extract_job_button",
            ):

                try:
                    with st.spinner(
                        "Analyzing job description..."
                    ):

                        result = extract_job_description(
                            uploaded_file
                        )

                    st.session_state["job_extraction"] = result

                    st.success(
                        "Job description analyzed successfully."
                    )

                except requests.HTTPError as error:

                    response = error.response

                    if (
                        response is not None
                        and response.status_code == 503
                    ):

                        try:
                            error_data = response.json()
                            detail = error_data.get("detail", {})

                            if (
                                isinstance(detail, dict)
                                and detail.get("code")
                                == "AI_SERVICE_UNAVAILABLE"
                            ):

                                st.error(
                                    "AI processing is temporarily unavailable."
                                )

                                st.info(
                                    "We couldn't analyze this job description "
                                    "right now. Your file could not be processed "
                                    "because the AI extraction service is "
                                    "temporarily unavailable."
                                )

                                st.caption(
                                    "Please try again in a few minutes."
                                )

                            else:

                                st.error(
                                    "Unable to analyze the job description."
                                )

                        except ValueError:

                            st.error(
                                "AI processing is temporarily unavailable."
                            )

                    else:

                        st.error(
                            "Unable to analyze the job description."
                        )

                except requests.RequestException:

                    st.error(
                        "Unable to connect to the recruitment system."
                    )

                except Exception:

                    st.error(
                        "Something went wrong while analyzing the "
                        "job description. Please try again."
                    )

    # =====================================================
    # Extracted Job Review
    # =====================================================

    if "job_extraction" in st.session_state:

        result = st.session_state["job_extraction"]

        job = result.get("job", {})

        st.html(
            """
            <div class="section-heading">

                <div class="section-eyebrow">
                    AI EXTRACTION
                </div>

                <div class="section-title">
                    Review Job Information
                </div>

                <div class="section-description">
                    Review the extracted information before saving
                    the job. You can edit any field if required.
                </div>

            </div>
            """
        )

        # -------------------------------------------------
        # Basic Information
        # -------------------------------------------------

        st.html(
            """
            <div class="profile-card">

                <div class="profile-card-header">

                    <div>
                        <div class="profile-card-title">
                            Basic Information
                        </div>

                        <div class="profile-card-description">
                            Information identified from the job description.
                        </div>
                    </div>

                </div>

            </div>
            """
        )

        col1, col2 = st.columns(2)

        with col1:

            title = st.text_input(
                "Job Title",
                value=job.get("title") or "",
                key="job_title",
            )

            department = st.text_input(
                "Department",
                value=job.get("department") or "",
                key="job_department",
            )

            location = st.text_input(
                "Location",
                value=job.get("location") or "",
                key="job_location",
            )

        with col2:

            employment_type = st.selectbox(
                "Employment Type",
                options=[
                    "unknown",
                    "full_time",
                    "part_time",
                    "contract",
                    "internship",
                    "temporary",
                    "freelance",
                ],
                index=[
                    "unknown",
                    "full_time",
                    "part_time",
                    "contract",
                    "internship",
                    "temporary",
                    "freelance",
                ].index(
                    job.get("employment_type")
                    if job.get("employment_type")
                    in [
                        "unknown",
                        "full_time",
                        "part_time",
                        "contract",
                        "internship",
                        "temporary",
                        "freelance",
                    ]
                    else "unknown"
                ),
                key="job_employment_type",
            )

            number_of_openings = st.number_input(
                "Number of Openings",
                min_value=1,
                value=(
                    int(job["number_of_openings"])
                    if job.get("number_of_openings") is not None
                    else 1
                ),
                step=1,
                key="job_openings",
            )

        description = st.text_area(
            "Job Description",
            value=job.get("description") or "",
            height=160,
            key="job_description",
        )

        # -------------------------------------------------
        # Experience
        # -------------------------------------------------

        st.markdown("### Experience")

        experience = job.get("experience") or {}

        exp_col1, exp_col2 = st.columns(2)

        with exp_col1:

            minimum_experience = st.number_input(
                "Minimum Years",
                min_value=0.0,
                value=float(
                    experience.get("minimum_years")
                    or 0
                ),
                step=0.5,
                key="job_min_experience",
            )

        with exp_col2:

            maximum_experience = st.number_input(
                "Maximum Years",
                min_value=0.0,
                value=float(
                    experience.get("maximum_years")
                    or 0
                ),
                step=0.5,
                key="job_max_experience",
            )

        # -------------------------------------------------
        # Salary
        # -------------------------------------------------

        st.markdown("### Salary")

        salary = job.get("salary") or {}

        salary_col1, salary_col2, salary_col3 = st.columns(3)

        with salary_col1:

            salary_minimum = st.number_input(
                "Minimum Salary",
                min_value=0.0,
                value=float(
                    salary.get("minimum")
                    or 0
                ),
                step=1000.0,
                key="job_salary_min",
            )

        with salary_col2:

            salary_maximum = st.number_input(
                "Maximum Salary",
                min_value=0.0,
                value=float(
                    salary.get("maximum")
                    or 0
                ),
                step=1000.0,
                key="job_salary_max",
            )

        with salary_col3:

            salary_currency = st.text_input(
                "Currency",
                value=salary.get("currency") or "",
                key="job_salary_currency",
            )

        # -------------------------------------------------
        # Skills
        # -------------------------------------------------

        st.markdown("### Skills")

        skills = job.get("skills") or []

        edited_skills = []

        for index, skill in enumerate(skills):

            skill_col1, skill_col2, skill_col3 = st.columns(
                [2, 1, 1]
            )

            with skill_col1:

                skill_name = st.text_input(
                    "Skill",
                    value=skill.get("name") or "",
                    key=f"skill_name_{index}",
                )

            with skill_col2:

                requirement_type = st.selectbox(
                    "Requirement",
                    options=[
                        "required",
                        "preferred",
                    ],
                    index=(
                        0
                        if skill.get("requirement_type")
                        != "preferred"
                        else 1
                    ),
                    key=f"skill_requirement_{index}",
                )

            with skill_col3:

                importance = st.selectbox(
                    "Importance",
                    options=[
                        "none",
                        "low",
                        "medium",
                        "high",
                    ],
                    index=[
                        "none",
                        "low",
                        "medium",
                        "high",
                    ].index(
                        skill.get("importance")
                        if skill.get("importance")
                        in [
                            "low",
                            "medium",
                            "high",
                        ]
                        else "none"
                    ),
                    key=f"skill_importance_{index}",
                )

            if skill_name.strip():

                edited_skills.append(
                    {
                        "name": skill_name,
                        "normalized_name": skill_name.lower().strip(),
                        "requirement_type": requirement_type,
                        "importance": (
                            None
                            if importance == "none"
                            else importance
                        ),
                    }
                )

        # -------------------------------------------------
        # Education
        # -------------------------------------------------

        st.markdown("### Education")

        education = job.get("education") or []

        edited_education = []

        for index, item in enumerate(education):

            degree = st.text_input(
                "Degree",
                value=item.get("degree") or "",
                key=f"education_degree_{index}",
            )

            field_of_study = st.text_input(
                "Field of Study",
                value=item.get("field_of_study") or "",
                key=f"education_field_{index}",
            )

            minimum_level = st.text_input(
                "Minimum Level",
                value=item.get("minimum_level") or "",
                key=f"education_level_{index}",
            )

            required = st.checkbox(
                "Required",
                value=item.get("required", True),
                key=f"education_required_{index}",
            )

            if (
                degree.strip()
                or field_of_study.strip()
                or minimum_level.strip()
            ):

                edited_education.append(
                    {
                        "degree": degree or None,
                        "field_of_study": field_of_study or None,
                        "minimum_level": minimum_level or None,
                        "required": required,
                    }
                )

        # -------------------------------------------------
        # Requirements
        # -------------------------------------------------

        st.markdown("### Responsibilities")

        responsibilities = job.get(
            "responsibilities"
        ) or []

        edited_responsibilities = []

        for index, item in enumerate(
            responsibilities
        ):

            content = st.text_area(
                f"Responsibility {index + 1}",
                value=item.get("content") or "",
                key=f"responsibility_{index}",
            )

            required = st.checkbox(
                "Required",
                value=item.get("required", True),
                key=f"responsibility_required_{index}",
            )

            if content.strip():

                edited_responsibilities.append(
                    {
                        "content": content,
                        "required": required,
                    }
                )

        st.markdown("### Qualifications")

        qualifications = job.get(
            "qualifications"
        ) or []

        edited_qualifications = []

        for index, item in enumerate(
            qualifications
        ):

            content = st.text_area(
                f"Qualification {index + 1}",
                value=item.get("content") or "",
                key=f"qualification_{index}",
            )

            required = st.checkbox(
                "Required",
                value=item.get("required", True),
                key=f"qualification_required_{index}",
            )

            if content.strip():

                edited_qualifications.append(
                    {
                        "content": content,
                        "required": required,
                    }
                )

        # -------------------------------------------------
        # Benefits
        # -------------------------------------------------

        st.markdown("### Benefits")

        benefits = job.get("benefits") or []

        edited_benefits = []

        for index, item in enumerate(
            benefits
        ):

            content = st.text_area(
                f"Benefit {index + 1}",
                value=item.get("content") or "",
                key=f"benefit_{index}",
            )

            if content.strip():

                edited_benefits.append(
                    {
                        "content": content,
                        "required": item.get(
                            "required",
                            False,
                        ),
                    }
                )

        # -------------------------------------------------
        # Confirm
        # -------------------------------------------------

        st.divider()

        if st.button(
            "Confirm & Save Job",
            type="primary",
            key="confirm_job_button",
        ):

            confirmation = {
                "document_id": result.get(
                    "document_id"
                ),
                "job": {
                    "title": title or None,
                    "department": department or None,
                    "location": location or None,
                    "employment_type": (
                        None
                        if employment_type == "unknown"
                        else employment_type
                    ),
                    "experience": {
                        "minimum_years": (
                            minimum_experience
                            if minimum_experience > 0
                            else None
                        ),
                        "maximum_years": (
                            maximum_experience
                            if maximum_experience > 0
                            else None
                        ),
                    },
                    "salary": {
                        "minimum": (
                            salary_minimum
                            if salary_minimum > 0
                            else None
                        ),
                        "maximum": (
                            salary_maximum
                            if salary_maximum > 0
                            else None
                        ),
                        "currency": (
                            salary_currency
                            or None
                        ),
                    },
                    "work_authorization": job.get(
                        "work_authorization"
                    ),
                    "number_of_openings": (
                        number_of_openings
                        if number_of_openings
                        else None
                    ),
                    "description": (
                        description
                        or None
                    ),
                    "skills": edited_skills,
                    "education": edited_education,
                    "responsibilities": (
                        edited_responsibilities
                    ),
                    "qualifications": (
                        edited_qualifications
                    ),
                    "benefits": edited_benefits,
                },
            }

            try:

                with st.spinner(
                    "Saving job..."
                ):

                    saved_job = confirm_job(
                        confirmation
                    )

                st.success(
                    "Job saved successfully."
                )

                st.session_state[
                    "confirmed_job"
                ] = saved_job

                del st.session_state[
                    "job_extraction"
                ]

            except Exception as error:

                st.error(
                    f"Unable to save job: {error}"
                )

    # =====================================================
    # Manual Entry
    # =====================================================

    with tab_manual:

        st.html(
            """
            <div class="profile-card">

                <div class="profile-card-header">

                    <div>
                        <div class="profile-card-title">
                            Enter Job Manually
                        </div>

                        <div class="profile-card-description">
                            Create a job without uploading a document.
                            Only the information available to you needs
                            to be provided.
                        </div>
                    </div>

                </div>

            </div>
            """
        )

        st.info(
            "Manual job creation will be added next."
        )