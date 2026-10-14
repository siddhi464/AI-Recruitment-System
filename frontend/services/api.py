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

    response = requests.post(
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

def update_job(job_id, job_data):
    url = f"{API_BASE_URL}/api/v1/jobs/{job_id}"
    response = requests.put(
        url,
        json=job_data,
        timeout=60,
    )
    response.raise_for_status()
    return response.json()

def update_job_status(job_id, job_status):
    url = f"{API_BASE_URL}/api/v1/jobs/{job_id}/status"

    response = requests.patch(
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

    response = requests.get(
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

    response = requests.post(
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

    response = requests.get(
        url,
        timeout=60,
    )

    response.raise_for_status()

    return response

def get_candidate_profile(candidate_id):
    url = f"{API_BASE_URL}/api/v1/candidates/{candidate_id}/profile"

    response = requests.get(url, timeout=60)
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

    response = requests.post(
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
    response = requests.get(
        f"{API_BASE_URL}/api/v1/resumes/{resume_id}/flags"
    )
    response.raise_for_status()
    return response.json()


def update_resume_flag_status(flag_id, status):
    response = requests.patch(
        f"{API_BASE_URL}/api/v1/resumes/flags/{flag_id}",
        json={"status": status},
    )
    response.raise_for_status()
    return response.json()