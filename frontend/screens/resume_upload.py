import streamlit as st

from services.api import get_jobs, upload_multiple_resumes
from components.layout import render_page_header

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


def _format_job_label(job):
    title = job.get("title") or "Untitled Job"
    location = job.get("location") or "Location not specified"

    return f"{title} — {location}"


def render_resume_upload():
    load_css()

    st.markdown(
        """
        <div class="page-header">
            <div>
                <h1>Upload Resumes</h1>
                <p>
                    Upload multiple candidate resumes for a specific job.
                </p>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )


    # ---------------------------------------------------------
    # Load Jobs
    # ---------------------------------------------------------

    try:
        jobs = get_jobs()
    except Exception as exc:
        st.error(f"Unable to load jobs: {exc}")
        return

    if not jobs:
        st.info(
            "No jobs are available yet. Create a job before uploading resumes."
        )
        return

    # ---------------------------------------------------------
    # Job Selection
    # ---------------------------------------------------------

    st.markdown("### Select Job")

    job_options = {
        _format_job_label(job): job
        for job in jobs
    }

    selected_label = st.selectbox(
        "Choose the job these resumes are being uploaded for",
        options=list(job_options.keys()),
    )

    selected_job = job_options[selected_label]
    selected_job_id = selected_job["id"]

    # ---------------------------------------------------------
    # File Upload
    # ---------------------------------------------------------

    st.markdown("### Candidate Resumes")

    uploaded_files = st.file_uploader(
        "Upload resumes",
        type=["pdf", "docx"],
        accept_multiple_files=True,
        help="Upload PDF or DOCX resumes. Maximum file size is 10 MB per file.",
    )

    if uploaded_files:
        st.caption(
            f"{len(uploaded_files)} "
            f"{'resume' if len(uploaded_files) == 1 else 'resumes'} selected"
        )

    # ---------------------------------------------------------
    # Upload
    # ---------------------------------------------------------

    if st.button(
        "Upload Resumes",
        type="primary",
        disabled=not uploaded_files,
        use_container_width=False,
    ):
        with st.spinner("Uploading resumes..."):
            try:
                result = upload_multiple_resumes(
                    files=uploaded_files,
                    job_id=selected_job_id,
                )

                st.success(
                    f"{result['successful_files']} resume(s) uploaded successfully."
                )

                if result["failed_files"] > 0:
                    st.warning(
                        f"{result['failed_files']} resume(s) could not be uploaded."
                    )

                st.markdown("### Upload Results")

                for item in result["results"]:
                    if item["success"]:
                        st.success(
                            f"✓ {item['filename']} uploaded successfully"
                        )
                    else:
                        st.error(
                            f"✕ {item['filename']}: {item['error']}"
                        )

            except Exception as exc:
                st.error(f"Resume upload failed: {exc}")