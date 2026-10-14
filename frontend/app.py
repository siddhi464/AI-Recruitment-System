import streamlit as st
import requests
from components.navigation import render_navigation
from screens.dashboard import render_dashboard
from screens.jobs import render_jobs
from screens.post_job import render_post_job
from screens.resume_upload import render_resume_upload
from screens.ai_screening import render_ai_screening
from screens.login import render_login
from services.api import get_current_user
# =========================================================
# Streamlit Configuration
# =========================================================

st.set_page_config(
    page_title="AI Screening System",
    page_icon="",
    layout="wide",
    initial_sidebar_state="expanded",
)

# =========================================================
# Authentication
# =========================================================

if not st.session_state.get("access_token"):
    st.session_state.pop("authenticated_user", None)
    render_login()
    st.stop()

if not st.session_state.get("authenticated_user"):
    try:
        st.session_state["authenticated_user"] = get_current_user()

    except requests.HTTPError as exc:
        if exc.response is not None and exc.response.status_code == 401:
            st.session_state.pop("access_token", None)
            st.session_state.pop("authenticated_user", None)

            st.warning("Your session has expired. Please sign in again.")
            render_login()
            st.stop()

        st.error("Unable to validate your session with the backend.")
        st.stop()

    except requests.RequestException:
        st.error(
            "Cannot connect to the backend. "
            "Please ensure the FastAPI server is running."
        )
        st.stop()


# =========================================================
# Navigation
# =========================================================

active_page = render_navigation()


# =========================================================
# Page Routing
# =========================================================

if active_page == "Dashboard":

    render_dashboard()

elif active_page == "AI Screening":

    render_ai_screening()


elif active_page == "Job Description":

    render_post_job()


elif active_page == "View Jobs":

    render_jobs()

elif active_page == "Upload Resumes":

    render_resume_upload()

