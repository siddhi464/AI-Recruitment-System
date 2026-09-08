import requests


API_BASE_URL = "http://127.0.0.1:8000"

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

    response = requests.post(
        url,
        files=files,
        timeout=60,
    )

    response.raise_for_status()

    return response.json()


def process_resume(resume_id):
    url = f"{API_BASE_URL}/api/v1/resumes/{resume_id}/process"

    response = requests.post(
        url,
        timeout=120,
    )

    response.raise_for_status()

    return response.json()


def get_resume_profile(resume_id):
    url = f"{API_BASE_URL}/api/v1/resumes/{resume_id}/profile"

    response = requests.get(
        url,
        timeout=60,
    )

    response.raise_for_status()

    return response.json()


# =========================================================
# Job APIs
# =========================================================

def get_jobs():
    url = f"{API_BASE_URL}/api/v1/jobs"

    response = requests.get(
        url,
        timeout=60,
    )

    response.raise_for_status()

    return response.json()


def get_job(job_id):
    url = f"{API_BASE_URL}/api/v1/jobs/{job_id}"

    response = requests.get(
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

    response = requests.post(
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

    response = requests.post(
        url,
        files=files,
        timeout=120,
    )

    response.raise_for_status()

    return response.json()


def confirm_job(confirmation):
    url = f"{API_BASE_URL}/api/v1/jobs/confirm"

    response = requests.post(
        url,
        json=confirmation,
        timeout=60,
    )

    response.raise_for_status()

    return response.json()


def create_job(job_data):
    url = f"{API_BASE_URL}/api/v1/jobs"

    response = requests.post(
        url,
        json=job_data,
        timeout=60,
    )

    response.raise_for_status()

    return response.json()