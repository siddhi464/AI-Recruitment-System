#Sidebar, Branding, Page selection

import streamlit as st
from pathlib import Path

PAGES = {
    "Workspace": [
        ("Dashboard", "dashboard"),
        ("AI Screening", "ai_screening"),
    ],
    "Job Management": [
        ("Job Description", "post_job"),
        ("View Jobs", "jobs"),
        ("Upload Resumes", "upload_resumes"),
    ],
}


def render_navigation():
    """
    Render the application sidebar and return the selected page.
    """

    with st.sidebar:

        # -------------------------------------------------
        # Application branding
        # -------------------------------------------------

        logo_path = (
            Path(__file__).resolve().parent.parent
            / "assets"
            / "hcl-logo.jpg"
        )

        st.image(
            str(logo_path),
            width=100,
        )

        st.title(" AI Resume Screening")

        st.caption("Recruitment Workspace")

        st.divider()

        # -------------------------------------------------
        # Navigation
        # -------------------------------------------------

        current_page = st.session_state.get(
            "active_page",
            "Dashboard",
        )

        selected_page = current_page

        for section, pages in PAGES.items():

            st.caption(section.upper())

            for label, page_key in pages:

                if st.button(
                    label,
                    key=f"navigation_{page_key}",
                    use_container_width=True,
                ):
                    selected_page = label

        st.divider()

        user = st.session_state.get("authenticated_user", {})

        if user:
            st.caption(f"Signed in as {user.get('email', 'Recruiter')}")

        if st.button("Sign out", use_container_width=True):
            st.session_state["auth_mode"] = "login"
            st.session_state.pop("access_token", None)
            st.session_state.pop("authenticated_user", None)
            st.session_state["active_page"] = "Dashboard"
            st.rerun()

        st.divider()

        # -------------------------------------------------
        # Workspace information
        # -------------------------------------------------

        st.caption("AI-assisted recruitment")

        st.caption(
            "Outputs are advisory and should be reviewed "
            "by the recruiter."
        )

    # -----------------------------------------------------
    # Persist selected page
    # -----------------------------------------------------

    st.session_state["active_page"] = selected_page

    return selected_page