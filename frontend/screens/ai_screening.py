import streamlit as st

from services.api import (
    get_jobs,
    screen_candidates,
    get_resume_profile,
    get_resume_file,
    get_candidate_profile,
    analyze_candidate,
    get_resume_flags,
    update_resume_flag_status,
)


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

def render_resume_consistency(resume_id):
    st.subheader("Resume Consistency Issues Found!")

    try:
        result = get_resume_flags(resume_id)
        flags = result.get("flags", [])

    except Exception as exc:
        st.error(f"Unable to load resume consistency checks: {exc}")
        return

    if not flags:
        st.success("No consistency flags found for this resume.")
        return

    open_flags = [
        flag
        for flag in flags
        if flag["status"] == "open"
    ]

    reviewed_flags = [
        flag
        for flag in flags
        if flag["status"] == "reviewed"
    ]

    dismissed_flags = [
        flag
        for flag in flags
        if flag["status"] == "dismissed"
    ]

    st.caption(
        f"{len(open_flags)} open · "
        f"{len(reviewed_flags)} reviewed · "
        f"{len(dismissed_flags)} dismissed"
    )

    for flag in flags:
        status = flag["status"]
        severity = flag["severity"]

        if status == "open":
            status_label = "Open"
        elif status == "reviewed":
            status_label = "Reviewed"
        else:
            status_label = "Dismissed"

        with st.container(border=True):
            col1, col2 = st.columns([4, 1])

            with col1:
                st.markdown(f"**{flag['title']}**")

                st.caption(
                    f"{severity.upper()} · "
                    f"{flag['source'].replace('_', ' ').title()} · "
                    f"{status_label}"
                )

                st.write(flag["description"])

            with col2:
                st.write("")

                if status == "open":
                    if st.button(
                        "Review",
                        key=f"review_flag_{flag['id']}",
                        use_container_width=True,
                    ):
                        try:
                            update_resume_flag_status(
                                flag["id"],
                                "reviewed",
                            )
                            st.rerun()
                        except Exception as exc:
                            st.error(
                                f"Unable to update flag: {exc}"
                            )

                    if st.button(
                        "Dismiss",
                        key=f"dismiss_flag_{flag['id']}",
                        use_container_width=True,
                    ):
                        try:
                            update_resume_flag_status(
                                flag["id"],
                                "dismissed",
                            )
                            st.rerun()
                        except Exception as exc:
                            st.error(
                                f"Unable to update flag: {exc}"
                            )

            evidence = flag.get("evidence")

            if evidence:
                with st.expander("View evidence"):
                    st.json(evidence)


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
# Candidate Details
# =========================================================


def _render_candidate_details(
    resume_id=None, 
    candidate_id=None,
    screening_request=None, 
    ):

    if st.button("← Back to Screening Results"):
        st.session_state["view_candidate_resume_id"] = None
        st.session_state["view_candidate_id"] = None
        st.rerun()

    try:
        if resume_id:
            profile = get_resume_profile(resume_id)

        elif candidate_id:
            profile = get_candidate_profile(candidate_id)

        else:
            st.error("Candidate information is unavailable.")
            return

    except Exception as e:
        st.error(f"Unable to load candidate details: {e}")
        return

    candidate = profile.get("candidate", {})
    professional = profile.get(
        "professional_profile"
    )

    # -----------------------------------------------------
    # Header
    # -----------------------------------------------------

    st.title(
        candidate.get("full_name")
        or "Candidate Details"
    )

    resume_data = profile.get("resume")

    profile_resume_id = (
        resume_data.get("id")
        if resume_data
        else None
    )

    st.caption(
        f"Resume #{profile_resume_id or resume_id or 'N/A'}"
    )

    # -----------------------------------------------------
    # Contact Information
    # -----------------------------------------------------

    st.subheader("Contact Information")

    col1, col2 = st.columns(2)

    with col1:
        st.write("**Email**")
        st.write(
            candidate.get("email")
            or "Not available"
        )

        st.write("**Phone**")
        st.write(
            candidate.get("phone")
            or "Not available"
        )

        st.write("**Location**")
        st.write(
            candidate.get("location")
            or "Not available"
        )

    with col2:
        st.write("**LinkedIn**")
        if candidate.get("linkedin_url"):
            st.write(candidate["linkedin_url"])
        else:
            st.write("Not available")

        st.write("**GitHub**")
        if candidate.get("github_url"):
            st.write(candidate["github_url"])
        else:
            st.write("Not available")

        st.write("**Portfolio**")
        if candidate.get("portfolio_url"):
            st.write(candidate["portfolio_url"])
        else:
            st.write("Not available")

    st.divider()
    st.subheader("Alert!")
    if profile_resume_id:
        render_resume_consistency(profile_resume_id)

    # -----------------------------------------------------
    # AI Candidate Analysis
    # -----------------------------------------------------

    st.divider()
    st.subheader("AI Candidate Analysis")

    st.caption(
        "AI-generated analysis is advisory only and should be reviewed "
        "by the recruiter alongside the candidate's resume and profile."
    )

    analysis_request = None

    if screening_request:
        source_type = screening_request.get("source_type")

        # -------------------------------------------------
        # Existing Job
        # -------------------------------------------------

        if source_type == "existing_job":
            job_id = screening_request.get("job_id")

            if job_id:
                analysis_request = {
                    "job_id": job_id,
                }

        # -------------------------------------------------
        # Job Description
        # -------------------------------------------------

        elif source_type == "text_jd":
            jd_text = screening_request.get("jd_text")

            if jd_text:
                analysis_request = {
                    "screening_context": {
                        "type": "job_description",
                        "description": jd_text,
                    }
                }

        # -------------------------------------------------
        # Natural Language Search
        # -------------------------------------------------

        elif source_type == "natural_language_query":
            query_text = screening_request.get("query_text")

            if query_text:
                analysis_request = {
                    "screening_context": {
                        "type": "natural_language_query",
                        "query": query_text,
                    }
                }

    if not analysis_request:
        st.info(
            "AI analysis context is unavailable for this candidate."
        )
    else:
        try:
            with st.spinner(
                "Generating candidate analysis..."
            ):
                analysis_response = analyze_candidate(
                    candidate_id=candidate.get("id"),
                    resume_id=profile_resume_id,
                    **analysis_request,
                )

            analysis = analysis_response.get(
                "analysis",
                {},
            )

            # ---------------------------------------------
            # Summary
            # ---------------------------------------------

            summary_data = analysis.get(
                "summary",
                {},
            )

            summary_text = summary_data.get(
                "summary"
            )

            if summary_text:
                st.markdown("#### Candidate Summary")
                st.write(summary_text)

            # ---------------------------------------------
            # Why This Candidate
            # ---------------------------------------------

            why_candidate = analysis.get(
                "why_candidate",
                [],
            )

            if why_candidate:
                st.markdown("#### Why This Candidate")

                for reason in why_candidate:
                    st.write(f"• {reason}")

            # ---------------------------------------------
            # Match Analysis
            # ---------------------------------------------

            match_analysis = analysis.get(
                "match_analysis",
                {},
            )

            strengths = match_analysis.get(
                "strengths",
                [],
            )

            skill_gaps = match_analysis.get(
                "skill_gaps",
                [],
            )

            experience_analysis = match_analysis.get(
                "experience_analysis"
            )

            if strengths:
                st.markdown("#### Relevant Strengths")

                for strength in strengths:
                    st.write(f"✓ {strength}")

            if skill_gaps:
                st.markdown("#### Skill Gaps / Missing Evidence")

                for gap in skill_gaps:
                    st.write(f"• {gap}")

            if experience_analysis:
                st.markdown("#### Experience Analysis")
                st.write(experience_analysis)

            # ---------------------------------------------
            # Interview Questions
            # ---------------------------------------------

            interview_questions = analysis.get(
                "interview_questions",
                [],
            )

            if interview_questions:
                st.markdown("#### Suggested Interview Questions")

                for index, question in enumerate(
                    interview_questions,
                    start=1,
                ):
                    st.write(
                        f"{index}. {question}"
                    )

        except Exception as exc:
            st.error(
                f"Could not generate candidate analysis: {exc}"
            )

    # -----------------------------------------------------
    # Professional Profile
    # -----------------------------------------------------

    if professional:
        st.subheader("Professional Profile")

        summary = professional.get(
            "professional_summary"
        )

        if summary:
            st.write(summary)

        col1, col2, col3 = st.columns(3)

        with col1:
            st.write("**Current Role**")
            st.write(
                professional.get("current_job_title")
                or "Not available"
            )

        with col2:
            st.write("**Seniority**")
            st.write(
                str(
                    professional.get(
                        "seniority_level"
                    )
                    or "Not available"
                ).replace("_", " ").title()
            )

        with col3:
            st.write("**Total Experience**")

            years = professional.get(
                "total_experience_years"
            )

            if years is not None:
                st.write(f"{years:g} years")
            else:
                st.write("Not available")

        roles = professional.get(
            "primary_roles",
            [],
        )

        if roles:
            st.write("**Primary Roles**")
            st.write(" · ".join(roles))

        industries = professional.get(
            "industries",
            [],
        )

        if industries:
            st.write("**Industries**")
            st.write(" · ".join(industries))

        domains = professional.get(
            "domains",
            [],
        )

        if domains:
            st.write("**Domains**")
            st.write(" · ".join(domains))

        st.divider()

    # -----------------------------------------------------
    # Work Experience
    # -----------------------------------------------------

    st.subheader("Work Experience")

    experiences = profile.get(
        "work_experience",
        [],
    )

    if not experiences:
        st.caption("No work experience available.")
    else:
        for experience in experiences:
            company = experience.get(
                "company",
                "Unknown company",
            )

            job_title = experience.get(
                "job_title",
                "Unknown role",
            )

            st.markdown(
                f"**{job_title} — {company}**"
            )

            location = experience.get("location")

            if location:
                st.caption(location)

            start = experience.get("start_date")
            end = experience.get("end_date")

            if start or end:
                st.write(
                    f"{start or 'Unknown'} — "
                    f"{'Present' if experience.get('is_current') else end or 'Unknown'}"
                )

            description = experience.get(
                "description"
            )

            if description:
                st.write(description)

            responsibilities = experience.get(
                "responsibilities",
                [],
            )

            if responsibilities:
                for item in responsibilities:
                    st.write(f"• {item}")

            achievements = experience.get(
                "achievements",
                [],
            )

            if achievements:
                st.write("**Achievements**")
                for item in achievements:
                    st.write(f"• {item}")

            st.divider()

    # -----------------------------------------------------
    # Education
    # -----------------------------------------------------

    st.subheader("Education")

    education = profile.get(
        "education",
        [],
    )

    if not education:
        st.caption("No education information available.")
    else:
        for item in education:
            institution = item.get(
                "institution",
                "Unknown institution",
            )

            degree = item.get("degree")

            if degree:
                st.markdown(
                    f"**{degree} — {institution}**"
                )
            else:
                st.markdown(
                    f"**{institution}**"
                )

            field = item.get("field_of_study")

            if field:
                st.write(f"Field: {field}")

            start = item.get("start_date")
            end = item.get("end_date")

            if start or end:
                st.caption(
                    f"{start or ''} — {end or ''}"
                )

            grade = item.get("grade")

            if grade:
                st.write(f"Grade: {grade}")

            st.divider()

    # -----------------------------------------------------
    # Projects
    # -----------------------------------------------------

    st.subheader("Projects")

    projects = profile.get(
        "projects",
        [],
    )

    if not projects:
        st.caption("No projects available.")
    else:
        for project in projects:
            st.markdown(
                f"**{project.get('name', 'Unnamed project')}**"
            )

            description = project.get(
                "description"
            )

            if description:
                st.write(description)

            technologies = project.get(
                "technologies",
                [],
            )

            if technologies:
                st.write(
                    "**Technologies:** "
                    + " · ".join(technologies)
                )

            skills = project.get(
                "skills",
                [],
            )

            if skills:
                st.write(
                    "**Skills:** "
                    + " · ".join(skills)
                )

            url = project.get("url")

            if url:
                st.write(f"Project URL: {url}")

            st.divider()

    # -----------------------------------------------------
    # Skills
    # -----------------------------------------------------

    st.subheader("Skills")

    skill_evidence = profile.get(
        "skill_evidence",
        [],
    )

    if not skill_evidence:
        st.caption("No skill information available.")
    else:
        for skill in skill_evidence:
            name = skill.get(
                "name",
                "Unknown skill",
            )

            details = []

            years = skill.get(
                "years_of_experience"
            )

            if years is not None:
                details.append(
                    f"{years:g} yrs"
                )

            proficiency = skill.get(
                "proficiency"
            )

            if proficiency:
                details.append(
                    f"Proficiency: {proficiency}"
                )

            if details:
                st.write(
                    f"**{name}** — "
                    + " · ".join(details)
                )
            else:
                st.write(f"**{name}**")

    st.divider()

    # -----------------------------------------------------
    # Certifications
    # -----------------------------------------------------

    st.subheader("Certifications")

    certifications = profile.get(
        "certifications",
        [],
    )

    if not certifications:
        st.caption("No certifications available.")
    else:
        for certification in certifications:
            st.markdown(
                f"**{certification.get('name', 'Unnamed certification')}**"
            )

            organization = certification.get(
                "issuing_organization"
            )

            if organization:
                st.write(
                    f"Issued by: {organization}"
                )

            issue_date = certification.get(
                "issue_date"
            )

            if issue_date:
                st.caption(
                    f"Issued: {issue_date}"
                )

    st.divider()

    # -----------------------------------------------------
    # Languages
    # -----------------------------------------------------

    st.subheader("Languages")

    languages = profile.get(
        "languages",
        [],
    )

    if not languages:
        st.caption("No languages available.")
    else:
        for language in languages:
            name = language.get(
                "language",
                "Unknown",
            )

            proficiency = language.get(
                "proficiency"
            )

            if proficiency:
                st.write(
                    f"**{name}** — {proficiency}"
                )
            else:
                st.write(f"**{name}**")

    st.divider()

    # -----------------------------------------------------
    # Resume
    # -----------------------------------------------------

    st.subheader("Resume")

    resume = profile.get(
        "resume"
    )

    if not resume:
        st.info(
            "No completed resume is available for this candidate."
        )
        return

    filename = resume.get(
        "original_filename",
        "Resume",
    )

    file_type = resume.get(
        "file_type",
        "",
    ).lower()

    # IMPORTANT:
    # Always use the resume ID returned by the profile.
    # For All Candidates screening, the original
    # screening result may have resume_id=None.
    profile_resume_id = resume.get("id")

    st.write(f"**{filename}**")

    if not profile_resume_id:
        st.warning(
            "Resume information is available, but the resume ID is missing."
        )
        return

    if st.button(
        "View Resume",
        key=f"view_resume_{profile_resume_id}",
    ):
        try:
            with st.spinner("Loading resume..."):
                response = get_resume_file(
                    profile_resume_id
                )

            if file_type == "pdf":
                st.pdf(response.content)

            elif file_type == "docx":
                st.download_button(
                    label="Open / Download Resume",
                    data=response.content,
                    file_name=filename,
                    mime=(
                        "application/vnd.openxmlformats-officedocument."
                        "wordprocessingml.document"
                    ),
                    key=f"download_resume_{profile_resume_id}",
                )

            else:
                st.warning(
                    "This resume file type cannot be displayed."
                )

        except Exception as exc:
            st.error(
                f"Could not load resume: {exc}"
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

    resume_id = match.get("resume_id")
    candidate_id = match.get("candidate_id")

    if resume_id or candidate_id:
        if st.button(
            "View Candidate",
            key=f"view_candidate_{candidate_id}_{resume_id}_{index}",
        ):
            st.session_state["view_candidate_resume_id"] = resume_id
            st.session_state["view_candidate_id"] = candidate_id
            st.rerun()


# =========================================================
# Main Screen
# =========================================================

def render_ai_screening():
    load_css()
    st.title("AI Screening")

    st.caption(
        "Screen candidates against an existing job, a new job description, "
        "or a natural-language recruiter query."
    )

    st.info(
        "AI-generated screening results are advisory only. "
        "Recruiters should review candidate profiles and make the final decision."
    )

    # =========================================================
    # Screening Source
    # =========================================================

    st.subheader("Screening Source")

    screening_source = st.radio(
        "Choose how you want to screen candidates",
        options=[
            "Existing Job",
            "Job Description",
            "Natural Language Search",
        ],
        horizontal=True,
    )

    screening_request = None

    # =========================================================
    # Existing Job
    # =========================================================

    if screening_source == "Existing Job":

        jobs = get_jobs()

        if not jobs:
            st.warning(
                "No jobs are available yet. Create a job before using "
                "existing-job screening."
            )
            return

        job_options = {
            _format_job_label(job): job["id"]
            for job in jobs
        }

        selected_job_label = st.selectbox(
            "Select Job",
            options=list(job_options.keys()),
        )

        selected_job_id = job_options[selected_job_label]

        candidate_scope_label = st.radio(
            "Candidate Pool",
            options=[
                "All Candidates",
                "Job Applicants",
            ],
            horizontal=True,
        )

        candidate_scope = (
            "all_candidates"
            if candidate_scope_label == "All Candidates"
            else "job_applicants"
        )

        screening_request = {
            "source_type": "existing_job",
            "job_id": selected_job_id,
            "candidate_scope": candidate_scope,
        }

    # =========================================================
    # Job Description
    # =========================================================

    elif screening_source == "Job Description":

        jd_text = st.text_area(
            "Job Description",
            placeholder=(
                "Paste the job description here...\n\n"
                "Example:\n"
                "Enter a job description with the following details:\n"
                "• Job title/role\n"
                "• Required and Preferred skills\n"
                "• Experience Requirements\n"
                "• Education/Qualification Requirements\n"
                "• Location if applicable\n\n"
                "For shorter queries use Natural Language Search"
            ),
            height=250,
        )

        st.caption(
            "This job description is used only for this screening session "
            "and is not stored as a job."
        )

        if jd_text.strip():
            screening_request = {
                "source_type": "text_jd",
                "jd_text": jd_text.strip(),
                "candidate_scope": "all_candidates",
            }

    # =========================================================
    # Natural Language Search
    # =========================================================

    elif screening_source == "Natural Language Search":

        query_text = st.text_area(
            "Recruiter Query",
            placeholder=(
                "Examples:\n"
                "• Show candidates with Python and Azure skills\n"
                "• More than 3 years of experience\n"
                "• Candidates suitable for a Data Analyst role\n"
                "• Python developers with more than 3 years of experience"
            ),
            height=150,
        )

        st.caption(
            "Use natural language to describe the candidate criteria. "
            "The query is used only for this screening session."
        )

        if query_text.strip():
            screening_request = {
                "source_type": "natural_language_query",
                "query_text": query_text.strip(),
                "candidate_scope": "all_candidates",
            }

    # =========================================================
    # Run Screening
    # =========================================================

    st.divider()

    run_screening = st.button(
        "Run Screening",
        type="primary",
        use_container_width=False,
    )

    if run_screening:

        if screening_request is None:
            st.warning(
                "Please provide the information required for screening."
            )
            return

        try:
            with st.spinner(
                "Screening candidates... This may take a moment."
            ):
                results = screen_candidates(screening_request)

            st.session_state["ai_screening_results"] = results
            st.session_state["ai_screening_request"] = screening_request

        except Exception as exc:
            st.error(
                f"Screening could not be completed: {exc}"
            )
            return

    # =========================================================
    # Display Results
    # =========================================================

    results = st.session_state.get("ai_screening_results")

    if not results:
        return

    st.divider()

    st.subheader("Screening Results")

    total_candidates = results.get("total_candidates", 0)

    st.caption(
        f"{total_candidates} candidate(s) screened."
    )

    matches = results.get("matches", [])

    if not matches:
        st.info(
            "No candidates matched the screening criteria."
        )
        return

    # =========================================================
    # Display Result Count
    # =========================================================

    display_option = st.selectbox(
        "Display Results",
        options=[
            "All",
            "Top 5",
            "Top 3",
        ],
        index=0,
    )

    if display_option == "Top 3":
        visible_matches = matches[:3]

    elif display_option == "Top 5":
        visible_matches = matches[:5]

    else:
        visible_matches = matches

    st.caption(
        f"Showing {len(visible_matches)} of {len(matches)} screened candidates."
    )

    # =========================================================
    # Candidate Details
    # =========================================================

    selected_resume_id = st.session_state.get(
        "view_candidate_resume_id"
    )

    selected_candidate_id = st.session_state.get(
        "view_candidate_id"
    )

    if selected_resume_id or selected_candidate_id:
        _render_candidate_details(
            resume_id=selected_resume_id,
            candidate_id=selected_candidate_id,
            screening_request=st.session_state.get("ai_screening_request"),
        )

    else:
        for index, match in enumerate(visible_matches):
            _render_candidate_card(match, index)


    