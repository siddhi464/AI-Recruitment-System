import requests
import streamlit as st

from services.api import (
    extract_job_description,
    confirm_job,
    create_job,
    update_job,
)
from components.layout import (
    render_page_header,
    render_section_header,
)
from pathlib import Path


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


# =========================================================
# Constants
# =========================================================

EMPLOYMENT_TYPES = [
    "unknown",
    "full_time",
    "part_time",
    "contract",
    "internship",
    "temporary",
    "freelance",
]

REQUIREMENT_TYPES = [
    "required",
    "preferred",
]

IMPORTANCE_LEVELS = [
    "none",
    "low",
    "medium",
    "high",
]


# =========================================================
# Formatting Helpers
# =========================================================

def _format_employment_type(value):
    if not value:
        return "Not specified"

    return value.replace("_", " ").title()


# =========================================================
# AI Extraction Error Handler
# =========================================================

def _handle_extraction_error(error):

    if not isinstance(error, requests.HTTPError):

        if isinstance(error, requests.RequestException):
            st.error(
                "Unable to connect to the recruitment system."
            )
        else:
            st.error(
                "Something went wrong while analyzing the "
                "job description. Please try again."
            )

        return

    response = error.response

    if response is not None and response.status_code == 503:

        try:
            error_data = response.json()
            detail = error_data.get("detail", {})

            if (
                isinstance(detail, dict)
                and detail.get("code") == "AI_SERVICE_UNAVAILABLE"
            ):
                st.error(
                    "AI processing is temporarily unavailable."
                )

                st.info(
                    "We couldn't analyze this job description "
                    "right now because the AI extraction service "
                    "is temporarily unavailable."
                )

                st.caption(
                    "Please try again in a few minutes."
                )

                return

        except ValueError:
            pass

    st.error("Unable to analyze the job description.")


# =========================================================
# Basic Information
# =========================================================

def _render_basic_information(job, key_prefix):

    render_section_header(
        title="Basic Information",
        description="Core information about the position.",
    )

    col1, col2 = st.columns(2)

    with col1:

        title = st.text_input(
            "Job Title",
            value=job.get("title") or "",
            key=f"{key_prefix}_title",
        )

        department = st.text_input(
            "Department",
            value=job.get("department") or "",
            key=f"{key_prefix}_department",
        )

        location = st.text_input(
            "Location",
            value=job.get("location") or "",
            key=f"{key_prefix}_location",
        )

    with col2:

        current_type = job.get("employment_type")

        employment_index = (
            EMPLOYMENT_TYPES.index(current_type)
            if current_type in EMPLOYMENT_TYPES
            else 0
        )

        employment_type = st.selectbox(
            "Employment Type",
            options=EMPLOYMENT_TYPES,
            index=employment_index,
            format_func=_format_employment_type,
            key=f"{key_prefix}_employment_type",
        )

        openings = job.get("number_of_openings")

        number_of_openings = st.number_input(
            "Number of Openings",
            min_value=1,
            value=int(openings) if openings is not None else 1,
            step=1,
            key=f"{key_prefix}_openings",
        )

    description = st.text_area(
        "Job Description",
        value=job.get("description") or "",
        height=180,
        key=f"{key_prefix}_description",
        placeholder=(
            "Describe the role, responsibilities and "
            "what the candidate will be expected to do..."
        ),
    )

    return {
        "title": title,
        "department": department,
        "location": location,
        "employment_type": (
            None if employment_type == "unknown"
            else employment_type
        ),
        "number_of_openings": number_of_openings,
        "description": description,
    }


# =========================================================
# Experience
# =========================================================

def _render_experience(job, key_prefix):

    render_section_header(
        title="Experience",
        description=(
            "Define the expected professional experience "
            "for the position."
        ),
    )

    experience = job.get("experience") or {}

    col1, col2 = st.columns(2)

    with col1:

        minimum = experience.get("minimum_years")

        minimum_experience = st.number_input(
            "Minimum Years",
            min_value=0.0,
            value=float(minimum or 0),
            step=0.5,
            key=f"{key_prefix}_min_experience",
        )

    with col2:

        maximum = experience.get("maximum_years")

        maximum_experience = st.number_input(
            "Maximum Years",
            min_value=0.0,
            value=float(maximum or 0),
            step=0.5,
            key=f"{key_prefix}_max_experience",
        )

    return {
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
    }


# =========================================================
# Salary
# =========================================================

def _render_salary(job, key_prefix):

    render_section_header(
        title="Salary",
        description=(
            "Optional compensation information for the position."
        ),
    )

    salary = job.get("salary") or {}

    col1, col2, col3 = st.columns(3)

    with col1:

        minimum = st.number_input(
            "Minimum Salary",
            min_value=0.0,
            value=float(salary.get("minimum") or 0),
            step=1000.0,
            key=f"{key_prefix}_salary_min",
        )

    with col2:

        maximum = st.number_input(
            "Maximum Salary",
            min_value=0.0,
            value=float(salary.get("maximum") or 0),
            step=1000.0,
            key=f"{key_prefix}_salary_max",
        )

    with col3:

        currency = st.text_input(
            "Currency",
            value=salary.get("currency") or "",
            key=f"{key_prefix}_salary_currency",
            placeholder="e.g. INR",
        )

    return {
        "minimum": minimum if minimum > 0 else None,
        "maximum": maximum if maximum > 0 else None,
        "currency": currency or None,
    }


# =========================================================
# Skills
# =========================================================

def _render_skills(job, key_prefix, allow_add=True):

    render_section_header(
        title="Skills",
        description=(
            "Specify the skills expected for this position."
        ),
    )

    state_key = f"{key_prefix}_skills"

    if state_key not in st.session_state:
        st.session_state[state_key] = list(
            job.get("skills") or []
        )

    skills = st.session_state[state_key]

    if allow_add:

        if st.button(
            "＋ Add Skill",
            key=f"{key_prefix}_add_skill",
        ):

            skills.append(
                {
                    "name": "",
                    "requirement_type": "required",
                    "importance": "medium",
                }
            )

            st.session_state[state_key] = skills
            st.rerun()

    if not skills:

        st.caption(
            "No skills added yet. Click Add Skill to add one."
        )

        return []

    edited_skills = []

    for index, skill in enumerate(skills):

        with st.container(border=True):

            col1, col2, col3, col4 = st.columns(
                [2.2, 1.2, 1.2, 0.6]
            )

            with col1:

                skill_name = st.text_input(
                    "Skill",
                    value=skill.get("name") or "",
                    key=f"{key_prefix}_skill_name_{index}",
                )

            with col2:

                requirement = skill.get(
                    "requirement_type"
                )

                requirement_index = (
                    REQUIREMENT_TYPES.index(requirement)
                    if requirement in REQUIREMENT_TYPES
                    else 0
                )

                requirement_type = st.selectbox(
                    "Requirement",
                    options=REQUIREMENT_TYPES,
                    index=requirement_index,
                    key=(
                        f"{key_prefix}_skill_requirement_{index}"
                    ),
                )

            with col3:

                importance = skill.get("importance")

                importance_index = (
                    IMPORTANCE_LEVELS.index(importance)
                    if importance in IMPORTANCE_LEVELS
                    else 0
                )

                importance_value = st.selectbox(
                    "Importance",
                    options=IMPORTANCE_LEVELS,
                    index=importance_index,
                    key=(
                        f"{key_prefix}_skill_importance_{index}"
                    ),
                )

            with col4:

                st.write("")
                st.write("")

                if st.button(
                    "✕",
                    key=f"{key_prefix}_remove_skill_{index}",
                    help="Remove this skill",
                ):

                    skills.pop(index)
                    st.session_state[state_key] = skills
                    st.rerun()

        if skill_name.strip():

            edited_skills.append(
                {
                    "name": skill_name.strip(),
                    "normalized_name": (
                        skill_name.strip().lower()
                    ),
                    "requirement_type": requirement_type,
                    "importance": (
                        None
                        if importance_value == "none"
                        else importance_value
                    ),
                }
            )

    return edited_skills


# =========================================================
# Education
# =========================================================

def _render_education(job, key_prefix, allow_add=True):

    render_section_header(
        title="Education",
        description=(
            "Define education requirements for the position."
        ),
    )

    state_key = f"{key_prefix}_education"

    if state_key not in st.session_state:
        st.session_state[state_key] = list(
            job.get("education") or []
        )

    education = st.session_state[state_key]

    if allow_add:

        if st.button(
            "＋ Add Education",
            key=f"{key_prefix}_add_education",
        ):

            education.append(
                {
                    "degree": "",
                    "field_of_study": "",
                    "minimum_level": "",
                    "required": True,
                }
            )

            st.session_state[state_key] = education
            st.rerun()

    if not education:

        st.caption(
            "No education requirements added yet. "
            "Click Add Education to add one."
        )

        return []

    edited_education = []

    for index, item in enumerate(education):

        with st.container(border=True):

            col1, col2 = st.columns(2)

            with col1:

                degree = st.text_input(
                    "Degree",
                    value=item.get("degree") or "",
                    key=(
                        f"{key_prefix}_education_degree_{index}"
                    ),
                )

            with col2:

                field_of_study = st.text_input(
                    "Field of Study",
                    value=item.get("field_of_study") or "",
                    key=(
                        f"{key_prefix}_education_field_{index}"
                    ),
                )

            minimum_level = st.text_input(
                "Minimum Level",
                value=item.get("minimum_level") or "",
                key=(
                    f"{key_prefix}_education_level_{index}"
                ),
            )

            required = st.checkbox(
                "Required",
                value=item.get("required", True),
                key=(
                    f"{key_prefix}_education_required_{index}"
                ),
            )

            if st.button(
                "Remove Education",
                key=(
                    f"{key_prefix}_remove_education_{index}"
                ),
            ):

                education.pop(index)
                st.session_state[state_key] = education
                st.rerun()

        if (
            degree.strip()
            or field_of_study.strip()
            or minimum_level.strip()
        ):

            edited_education.append(
                {
                    "degree": degree.strip() or None,
                    "field_of_study": (
                        field_of_study.strip() or None
                    ),
                    "minimum_level": (
                        minimum_level.strip() or None
                    ),
                    "required": required,
                }
            )

    return edited_education


# =========================================================
# Responsibilities
# =========================================================

def _render_responsibilities(
    job,
    key_prefix,
    allow_add=True,
):

    render_section_header(
        title="Responsibilities",
        description=(
            "Describe the responsibilities associated "
            "with the role."
        ),
    )

    state_key = f"{key_prefix}_responsibilities"

    if state_key not in st.session_state:
        st.session_state[state_key] = list(
            job.get("responsibilities") or []
        )

    responsibilities = st.session_state[state_key]

    if allow_add:

        if st.button(
            "＋ Add Responsibility",
            key=f"{key_prefix}_add_responsibility",
        ):

            responsibilities.append(
                {
                    "content": "",
                    "required": True,
                }
            )

            st.session_state[state_key] = responsibilities
            st.rerun()

    if not responsibilities:

        st.caption(
            "No responsibilities added yet. "
            "Click Add Responsibility to add one."
        )

        return []

    edited_responsibilities = []

    for index, item in enumerate(responsibilities):

        with st.container(border=True):

            content = st.text_area(
                f"Responsibility {index + 1}",
                value=item.get("content") or "",
                key=(
                    f"{key_prefix}_responsibility_{index}"
                ),
                height=100,
            )

            required = st.checkbox(
                "Required",
                value=item.get("required", True),
                key=(
                    f"{key_prefix}_responsibility_required_{index}"
                ),
            )

            if st.button(
                "Remove Responsibility",
                key=(
                    f"{key_prefix}_remove_responsibility_{index}"
                ),
            ):

                responsibilities.pop(index)
                st.session_state[state_key] = responsibilities
                st.rerun()

        if content.strip():

            edited_responsibilities.append(
                {
                    "content": content.strip(),
                    "required": required,
                }
            )

    return edited_responsibilities


# =========================================================
# Qualifications
# =========================================================

def _render_qualifications(
    job,
    key_prefix,
    allow_add=True,
):

    render_section_header(
        title="Qualifications",
        description=(
            "Define the qualifications expected from candidates."
        ),
    )

    state_key = f"{key_prefix}_qualifications"

    if state_key not in st.session_state:
        st.session_state[state_key] = list(
            job.get("qualifications") or []
        )

    qualifications = st.session_state[state_key]

    if allow_add:

        if st.button(
            "＋ Add Qualification",
            key=f"{key_prefix}_add_qualification",
        ):

            qualifications.append(
                {
                    "content": "",
                    "required": True,
                }
            )

            st.session_state[state_key] = qualifications
            st.rerun()

    if not qualifications:

        st.caption(
            "No qualifications added yet. "
            "Click Add Qualification to add one."
        )

        return []

    edited_qualifications = []

    for index, item in enumerate(qualifications):

        with st.container(border=True):

            content = st.text_area(
                f"Qualification {index + 1}",
                value=item.get("content") or "",
                key=(
                    f"{key_prefix}_qualification_{index}"
                ),
                height=100,
            )

            required = st.checkbox(
                "Required",
                value=item.get("required", True),
                key=(
                    f"{key_prefix}_qualification_required_{index}"
                ),
            )

            if st.button(
                "Remove Qualification",
                key=(
                    f"{key_prefix}_remove_qualification_{index}"
                ),
            ):

                qualifications.pop(index)
                st.session_state[state_key] = qualifications
                st.rerun()

        if content.strip():

            edited_qualifications.append(
                {
                    "content": content.strip(),
                    "required": required,
                }
            )

    return edited_qualifications


# =========================================================
# Benefits
# =========================================================

def _render_benefits(
    job,
    key_prefix,
    allow_add=True,
):

    render_section_header(
        title="Benefits",
        description=(
            "Optional benefits associated with the position."
        ),
    )

    state_key = f"{key_prefix}_benefits"

    if state_key not in st.session_state:
        st.session_state[state_key] = list(
            job.get("benefits") or []
        )

    benefits = st.session_state[state_key]

    if allow_add:

        if st.button(
            "＋ Add Benefit",
            key=f"{key_prefix}_add_benefit",
        ):

            benefits.append(
                {
                    "content": "",
                    "required": False,
                }
            )

            st.session_state[state_key] = benefits
            st.rerun()

    if not benefits:

        st.caption(
            "No benefits added yet. "
            "Click Add Benefit to add one."
        )

        return []

    edited_benefits = []

    for index, item in enumerate(benefits):

        with st.container(border=True):

            content = st.text_area(
                f"Benefit {index + 1}",
                value=item.get("content") or "",
                key=f"{key_prefix}_benefit_{index}",
                height=90,
            )

            if st.button(
                "Remove Benefit",
                key=f"{key_prefix}_remove_benefit_{index}",
            ):

                benefits.pop(index)
                st.session_state[state_key] = benefits
                st.rerun()

        if content.strip():

            edited_benefits.append(
                {
                    "content": content.strip(),
                    "required": item.get("required", False),
                }
            )

    return edited_benefits


# =========================================================
# Build Job Payload
# =========================================================

def _build_job_payload(
    basic_information,
    experience,
    salary,
    skills,
    education,
    responsibilities,
    qualifications,
    benefits,
    work_authorization=None,
    status="active",
):

    return {
        "title": basic_information["title"] or None,
        "status": status,
        "department": basic_information["department"] or None,
        "location": basic_information["location"] or None,
        "employment_type": basic_information["employment_type"],
        "experience": experience,
        "salary": salary,
        "work_authorization": work_authorization,
        "number_of_openings": (
            basic_information["number_of_openings"] or None
        ),
        "description": basic_information["description"] or None,
        "skills": skills,
        "education": education,
        "responsibilities": responsibilities,
        "qualifications": qualifications,
        "benefits": benefits,
    }


# =========================================================
# Upload Job Description
# =========================================================

def _render_upload_flow():

    render_section_header(
        title="Upload Job Description",
        description=(
            "Upload a PDF or DOCX file and let the system "
            "extract the available job information."
        ),
    )

    uploaded_file = st.file_uploader(
        "Job description",
        type=["pdf", "docx"],
        key="job_description_upload",
        help="Supported formats: PDF and DOCX.",
    )

    if uploaded_file:

        st.caption(
            f"Selected file: {uploaded_file.name}"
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

                st.session_state[
                    "job_extraction"
                ] = result

                st.success(
                    "Job description analyzed successfully."
                )

                st.rerun()

            except Exception as error:

                _handle_extraction_error(error)

    if "job_extraction" not in st.session_state:
        return

    result = st.session_state[
        "job_extraction"
    ]

    job = result.get(
        "job",
        {},
    )

    st.divider()

    render_section_header(
        title="Review Extracted Information",
        description=(
            "Review and edit the information identified by "
            "the AI before saving the job."
        ),
    )

    basic_information = _render_basic_information(
        job,
        key_prefix="upload_job",
    )

    experience = _render_experience(
        job,
        key_prefix="upload_job",
    )

    salary = _render_salary(
        job,
        key_prefix="upload_job",
    )

    skills = _render_skills(
        job,
        key_prefix="upload_job",
        allow_add=True,
    )

    education = _render_education(
        job,
        key_prefix="upload_job",
        allow_add=True,
    )

    responsibilities = _render_responsibilities(
        job,
        key_prefix="upload_job",
        allow_add=True,
    )

    qualifications = _render_qualifications(
        job,
        key_prefix="upload_job",
        allow_add=True,
    )

    benefits = _render_benefits(
        job,
        key_prefix="upload_job",
        allow_add=True,
    )

    st.divider()

    st.caption(
        "Review the information above before saving."
    )

    button_col1, button_col2 = st.columns(2)

    with button_col1:

        save_draft = st.button(
            "Save as Draft",
            key="upload_save_draft_button",
            use_container_width=True,
        )

    with button_col2:

        publish_job = st.button(
            "Publish Job",
            type="primary",
            key="upload_publish_job_button",
            use_container_width=True,
        )

    selected_action = None

    if save_draft:
        selected_action = "draft"

    elif publish_job:
        selected_action = "active"

    if selected_action is None:
        return

    confirmation = {
        "document_id": result.get(
            "document_id"
        ),
        "job": _build_job_payload(
            basic_information,
            experience,
            salary,
            skills,
            education,
            responsibilities,
            qualifications,
            benefits,
            work_authorization=job.get(
                "work_authorization"
            ),
            status=selected_action,
        ),
    }

    try:

        with st.spinner(
            "Saving job as draft..."
            if selected_action == "draft"
            else "Publishing job..."
        ):

            saved_job = confirm_job(
                confirmation
            )

        st.session_state[
            "confirmed_job"
        ] = saved_job

        st.session_state.pop(
            "job_extraction",
            None,
        )

        if selected_action == "draft":

            st.success(
                "Job saved as draft."
            )

            st.info(
                "The draft is available in your Jobs "
                "workspace and can be published later."
            )

        else:

            st.success(
                "Job published successfully."
            )

            st.info(
                "The job is now active in your Jobs workspace."
            )

    except requests.RequestException:

        st.error(
            "Unable to connect to the recruitment system "
            "while saving the job."
        )

    except Exception as error:

        st.error(
            f"Unable to save job: {error}"
        )


# =========================================================
# Manual Job Creation
# =========================================================

def _render_manual_flow():

    render_section_header(
        title="Enter Job Manually",
        description=(
            "Create a position without uploading a document. "
            "Optional information can be left blank."
        ),
    )

    job = {}

    basic_information = _render_basic_information(
        job,
        key_prefix="manual_job",
    )

    experience = _render_experience(
        job,
        key_prefix="manual_job",
    )

    salary = _render_salary(
        job,
        key_prefix="manual_job",
    )

    skills = _render_skills(
        job,
        key_prefix="manual_job",
        allow_add=True,
    )

    education = _render_education(
        job,
        key_prefix="manual_job",
        allow_add=True,
    )

    responsibilities = _render_responsibilities(
        job,
        key_prefix="manual_job",
        allow_add=True,
    )

    qualifications = _render_qualifications(
        job,
        key_prefix="manual_job",
        allow_add=True,
    )

    benefits = _render_benefits(
        job,
        key_prefix="manual_job",
        allow_add=True,
    )

    st.divider()

    st.caption(
        "Review the information above before saving."
    )

    button_col1, button_col2 = st.columns(2)

    with button_col1:

        save_draft = st.button(
            "Save as Draft",
            key="manual_save_draft_button",
            use_container_width=True,
        )

    with button_col2:

        publish_job = st.button(
            "Publish Job",
            type="primary",
            key="manual_publish_job_button",
            use_container_width=True,
        )

    selected_action = None

    if save_draft:
        selected_action = "draft"

    elif publish_job:
        selected_action = "active"

    if selected_action is None:
        return

    if not basic_information["title"].strip():

        st.warning(
            "Please provide a job title before saving the job."
        )

        return

    payload = _build_job_payload(
        basic_information,
        experience,
        salary,
        skills,
        education,
        responsibilities,
        qualifications,
        benefits,
        status=selected_action,
    )

    try:

        with st.spinner(
            "Saving job as draft..."
            if selected_action == "draft"
            else "Publishing job..."
        ):

            saved_job = create_job(
                payload
            )

        st.session_state[
            "confirmed_job"
        ] = saved_job

        if selected_action == "draft":

            st.success(
                "Job saved as draft."
            )

            st.info(
                "The draft is available in your Jobs "
                "workspace and can be published later."
            )

        else:

            st.success(
                "Job published successfully."
            )

            st.info(
                "The job is now active in your Jobs workspace."
            )

    except requests.RequestException:

        st.error(
            "Unable to connect to the recruitment system "
            "while saving the job."
        )

    except Exception as error:

        st.error(
            f"Unable to save job: {error}"
        )


# =========================================================
# Edit Existing Draft
# =========================================================

def _render_edit_flow(editing_job):

    render_section_header(
        title="Edit Draft",
        description=(
            "Update the existing draft before saving it "
            "or publishing the position."
        ),
    )

    basic_information = _render_basic_information(
        editing_job,
        key_prefix="edit_job",
    )

    experience = _render_experience(
        editing_job,
        key_prefix="edit_job",
    )

    salary = _render_salary(
        editing_job,
        key_prefix="edit_job",
    )

    skills = _render_skills(
        editing_job,
        key_prefix="edit_job",
        allow_add=True,
    )

    education = _render_education(
        editing_job,
        key_prefix="edit_job",
        allow_add=True,
    )

    responsibilities = _render_responsibilities(
        editing_job,
        key_prefix="edit_job",
        allow_add=True,
    )

    qualifications = _render_qualifications(
        editing_job,
        key_prefix="edit_job",
        allow_add=True,
    )

    benefits = _render_benefits(
        editing_job,
        key_prefix="edit_job",
        allow_add=True,
    )

    st.divider()

    st.caption(
        "Review the updated information before saving."
    )

    button_col1, button_col2, button_col3 = st.columns(
        [1, 1, 1]
    )

    with button_col1:

        save_draft = st.button(
            "Save Changes",
            key="edit_save_draft_button",
            use_container_width=True,
        )

    with button_col2:

        publish_job = st.button(
            "Publish Job",
            type="primary",
            key="edit_publish_job_button",
            use_container_width=True,
        )

    with button_col3:

        cancel_edit = st.button(
            "Cancel",
            key="edit_cancel_button",
            use_container_width=True,
        )

    if cancel_edit:

        st.session_state.pop(
            "editing_job",
            None,
        )

        st.session_state.pop(
            "selected_job",
            None,
        )

        for key in [
            "edit_job_skills",
            "edit_job_education",
            "edit_job_responsibilities",
            "edit_job_qualifications",
            "edit_job_benefits",
        ]:
            st.session_state.pop(
                key,
                None,
            )

        st.session_state[
            "active_page"
        ] = "View Jobs"

        st.rerun()

    selected_action = None

    if save_draft:
        selected_action = "draft"

    elif publish_job:
        selected_action = "active"

    if selected_action is None:
        return

    if not basic_information["title"].strip():

        st.warning(
            "Please provide a job title before saving the job."
        )

        return

    payload = _build_job_payload(
        basic_information,
        experience,
        salary,
        skills,
        education,
        responsibilities,
        qualifications,
        benefits,
        work_authorization=editing_job.get(
            "work_authorization"
        ),
        status=selected_action,
    )

    try:

        with st.spinner(
            "Saving changes..."
            if selected_action == "draft"
            else "Publishing job..."
        ):

            saved_job = update_job(
                editing_job["id"],
                payload,
            )

        st.session_state[
            "confirmed_job"
        ] = saved_job

        st.session_state.pop(
            "editing_job",
            None,
        )

        for key in [
            "edit_job_skills",
            "edit_job_education",
            "edit_job_responsibilities",
            "edit_job_qualifications",
            "edit_job_benefits",
        ]:
            st.session_state.pop(
                key,
                None,
            )

        if selected_action == "draft":

            st.success(
                "Draft updated successfully."
            )

            st.info(
                "Your changes have been saved and the "
                "job remains a draft."
            )

        else:

            st.success(
                "Job published successfully."
            )

            st.info(
                "The job is now active in your Jobs workspace."
            )

    except requests.RequestException:

        st.error(
            "Unable to connect to the recruitment system "
            "while updating the job."
        )

    except Exception as error:

        st.error(
            f"Unable to update job: {error}"
        )


# =========================================================
# Main Screen
# =========================================================

def render_post_job():

    load_css()

    editing_job = st.session_state.get(
        "editing_job"
    )

    # =====================================================
    # Edit Mode
    # =====================================================

    if editing_job:

        render_page_header(
            title="Edit Draft",
            description=(
                "Update the existing draft and save your "
                "changes or publish the position."
            ),
            eyebrow="Job Management",
        )

        _render_edit_flow(
            editing_job
        )

        return

    # =====================================================
    # Normal Create Mode
    # =====================================================

    render_page_header(
        title="Job Description",
        description=(
            "Create a new position manually or use AI-assisted "
            "extraction from an existing job description."
        ),
        eyebrow="Job Management",
    )

    confirmed_job = st.session_state.get(
        "confirmed_job"
    )

    if confirmed_job:

        status = confirmed_job.get(
            "status",
            "active",
        )

        status_label = (
            "Draft"
            if status == "draft"
            else "Active"
        )

        with st.container(border=True):

            st.subheader(
                "Job saved successfully"
            )

            st.write(
                confirmed_job.get(
                    "title",
                    "The new position",
                )
            )

            st.caption(
                f"Status: {status_label}"
            )

            st.caption(
                "You can review the position from the Jobs section."
            )

            if st.button(
                "View Jobs",
                key="post_job_view_jobs",
            ):

                st.session_state.pop(
                    "confirmed_job",
                    None,
                )

                st.session_state[
                    "active_page"
                ] = "View Jobs"

                st.rerun()

        st.divider()

    tab_upload, tab_manual = st.tabs(
        [
            "Upload Job Description",
            "Enter Manually",
        ]
    )

    with tab_upload:

        _render_upload_flow()

    with tab_manual:

        _render_manual_flow()