import streamlit as st

from components.navigation import render_navigation
from screens.dashboard import render_dashboard
from screens.jobs import render_jobs
from screens.post_job import render_post_job
from screens.resume_upload import render_resume_upload
from screens.ai_screening import render_ai_screening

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

