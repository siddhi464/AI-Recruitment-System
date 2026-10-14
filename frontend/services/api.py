import requests
import streamlit as st

API_BASE_URL = "http://127.0.0.1:8000"


def api_request(method, url, **kwargs):
    """Send an API request with the current user's JWT, if available."""
    headers = dict(kwargs.pop("headers", {}) or {})

    token = st.session_state.get("access_token")

    if token:
        headers["Authorization"] = f"Bearer {token}"

    response = requests.request(
        method,
        url,
        headers=headers,
        **kwargs,
    )

    # Clear stale authentication when the backend rejects the token.
    if response.status_code == 401:
        st.session_state.pop("access_token", None)
        st.session_state.pop("authenticated_user", None)

    return response


def login(email, password):
    """Authenticate with the backend. Login itself does not need a token."""
    response = requests.post(
        f"{API_BASE_URL}/api/v1/auth/login",
        json={
            "email": email.strip().lower(),
            "password": password,
        },
        timeout=30,
    )

    if not response.ok:
        try:
            detail = response.json().get("detail", "Login failed.")
        except (ValueError, AttributeError):
            detail = "Login failed. Please try again."

        raise ValueError(detail)

    return response.json()

def register(email, password, invitation_code):
    """Register an invited HCL user. Registration does not need a JWT."""
    response = requests.post(
        f"{API_BASE_URL}/api/v1/auth/register",
        json={
            "email": email.strip().lower(),
            "password": password,
            "invitation_code": invitation_code.strip(),
        },
        timeout=30,
    )

    if not response.ok:
        try:
            detail = response.json().get("detail", "Registration failed.")
        except (ValueError, AttributeError):
            detail = "Registration failed. Please try again."

        if isinstance(detail, list):
            detail = "; ".join(
                item.get("msg", "Invalid registration details")
                for item in detail
            )

        raise ValueError(str(detail))

    return response.json()

def get_current_user():
    response = api_request(
        "GET",
        f"{API_BASE_URL}/api/v1/auth/me",
        timeout=30,
    )
    response.raise_for_status()
    return response.json()


# =========================================================
# Dashboard APIs
# =========================================================

def get_dashboard_jobs():
    return get_jobs()

# =========================================================
# Resume APIs
# =========================================================

def upload_resume(file):
    url = f"{API_BASE_URL}/api/v1/resumes/upload"

    files = {
        "file": (
            file.name,
            file.getvalue(),
            file.type,
        )
    }

    response = api_request(
         "POST",
        url,
        files=files,
        timeout=60,
    )

    response.raise_for_status()

    return response.json()


def process_resume(resume_id):
    url = f"{API_BASE_URL}/api/v1/resumes/{resume_id}/process"

    response = api_request(
         "POST",
        url,
        timeout=120,
    )

    response.raise_for_status()

    return response.json()


def get_resume_profile(resume_id):
    url = f"{API_BASE_URL}/api/v1/resumes/{resume_id}/profile"

    response = api_request(
         "GET",
        url,
        timeout=60,
    )

    response.raise_for_status()

    return response.json()

def upload_multiple_resumes(files, job_id=None):
    url = f"{API_BASE_URL}/api/v1/resumes/upload-multiple"

    multipart_files = []

    for file in files:
        multipart_files.append(
            (
                "files",
                (
                    file.name,
                    file.getvalue(),
                    file.type,
                ),
            )
        )

    data = {}

    if job_id is not None:
        data["job_id"] = str(job_id)

    response = api_request(
         "POST",
        url,
        files=multipart_files,
        data=data,
        timeout=120,
    )

    response.raise_for_status()

    return response.json()

# =========================================================
# Job APIs
# =========================================================

def get_jobs():
    url = f"{API_BASE_URL}/api/v1/jobs"

    response = api_request(
         "GET",
        url,
        timeout=60,
    )

    response.raise_for_status()

    return response.json()


def get_job(job_id):
    url = f"{API_BASE_URL}/api/v1/jobs/{job_id}"

    response = api_request(
         "GET",
        url,
        timeout=60,
    )

    response.raise_for_status()

    return response.json()


def upload_job_description(file):
    url = f"{API_BASE_URL}/api/v1/jobs/upload"

    files = {
        "file": (
            file.name,
            file.getvalue(),
            file.type,
        )
    }

    response = api_request(
         "POST",
        url,
        files=files,
        timeout=60,
    )

    response.raise_for_status()

    return response.json()


def extract_job_description(file):
    url = f"{API_BASE_URL}/api/v1/jobs/upload/extract"

    files = {
        "file": (
            file.name,
            file.getvalue(),
            file.type,
        )
    }

    response = api_request(
         "POST",
        url,
        files=files,
        timeout=120,
    )

    response.raise_for_status()

    return response.json()


def confirm_job(confirmation):
    url = f"{API_BASE_URL}/api/v1/jobs/confirm"

    response = api_request(
         "POST",
        url,
        json=confirmation,
        timeout=60,
    )

    response.raise_for_status()

    return response.json()


def create_job(job_data):
    url = f"{API_BASE_URL}/api/v1/jobs"

    response = api_request(
         "POST",
        url,
        json=job_data,
        timeout=60,
    )

    response.raise_for_status()

    return response.json()

def update_job(job_id, job_data):
    url = f"{API_BASE_URL}/api/v1/jobs/{job_id}"
    response = api_request(
         "PUT",
        url,
        json=job_data,
        timeout=60,
    )
    response.raise_for_status()
    return response.json()

def update_job_status(job_id, job_status):
    url = f"{API_BASE_URL}/api/v1/jobs/{job_id}/status"

    response = api_request(
         "PATCH",
        url,
        json=job_status,
        timeout=30,
    )

    response.raise_for_status()

    return response.json()
# =========================================================
# Matching APIs
# =========================================================

def get_job_matches(job_id):
    url = f"{API_BASE_URL}/api/v1/jobs/{job_id}/matches"

    response = api_request(
         "GET",
        url,
        timeout=120,
    )

    response.raise_for_status()

    return response.json()

# =========================================================
# Screening APIs
# =========================================================

def screen_candidates(screening_request):
    url = f"{API_BASE_URL}/api/v1/screening"

    response = api_request(
         "POST",
        url,
        json=screening_request,
        timeout=300,
    )

    if not response.ok:
        try:
            error_data = response.json()
            detail = error_data.get("detail", response.text)
        except Exception:
            detail = response.text

        raise Exception(f"Screening failed ({response.status_code}): {detail}")

    return response.json()

# ============================
# Getting Resume
# ============================
def get_resume_file(resume_id):
    url = f"{API_BASE_URL}/api/v1/resumes/{resume_id}/file"

    response = api_request(
         "GET",
        url,
        timeout=60,
    )

    response.raise_for_status()

    return response

def get_candidate_profile(candidate_id):
    url = f"{API_BASE_URL}/api/v1/candidates/{candidate_id}/profile"

    response = api_request(
         "GET", url, timeout=60)
    response.raise_for_status()

    return response.json()


# ============================
# Candidate Analysis APIs
# ============================

def analyze_candidate(
    candidate_id,
    resume_id=None,
    job_id=None,
    screening_context=None,
):
    url = f"{API_BASE_URL}/api/v1/candidates/{candidate_id}/analysis"

    payload = {}

    if resume_id is not None:
        payload["resume_id"] = resume_id

    if job_id is not None:
        payload["job_id"] = job_id

    if screening_context is not None:
        payload["screening_context"] = screening_context

    response = api_request(
         "POST",
        url,
        json=payload,
        timeout=180,
    )

    if not response.ok:
        try:
            error_data = response.json()
            detail = error_data.get(
                "detail",
                response.text,
            )
        except Exception:
            detail = response.text

        raise Exception(
            f"Candidate analysis failed "
            f"({response.status_code}): {detail}"
        )

    return response.json()

def get_resume_flags(resume_id):
    response = api_request(
         "GET",
        f"{API_BASE_URL}/api/v1/resumes/{resume_id}/flags",
    )
    response.raise_for_status()
    return response.json()


def update_resume_flag_status(flag_id, status):
    response = api_request(
         "PATCH",
        f"{API_BASE_URL}/api/v1/resumes/flags/{flag_id}",
        json={"status": status},
    )
    response.raise_for_status()
    return response.json()