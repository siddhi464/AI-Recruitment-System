import pytest

from app.services.auth_service import create_access_token


PROTECTED_REQUESTS = [
    ("GET", "/api/v1/candidates/1", None),
    ("POST", "/api/v1/candidates/1/analysis", {}),
    ("GET", "/api/v1/resumes/1", None),
    ("GET", "/api/v1/resumes/1/file", None),
    ("GET", "/api/v1/resumes/1/flags", None),
    ("GET", "/api/v1/resumes/batches/1", None),
    ("GET", "/api/v1/jobs", None),
    ("GET", "/api/v1/jobs/1/applications", None),
    ("GET", "/api/v1/jobs/1/matches", None),
    (
        "POST",
        "/api/v1/screening",
        {
            "source_type": "text_jd",
            "jd_text": "Python backend engineer with FastAPI experience.",
        },
    ),
]


@pytest.mark.parametrize(
    ("method", "path", "json_body"),
    PROTECTED_REQUESTS,
)
def test_protected_routes_reject_missing_authentication(
    client,
    method,
    path,
    json_body,
):
    response = client.request(method, path, json=json_body)

    # HTTPBearer currently may report 403 for a missing token.
    assert response.status_code in (401, 403)


def test_auth_me_rejects_missing_authentication(client):
    response = client.get("/api/v1/auth/me")

    assert response.status_code in (401, 403)


def test_valid_token_passes_protection_on_candidate_route(
    client,
    make_user,
):
    user = make_user()
    token = create_access_token(user.id)

    response = client.get(
        "/api/v1/candidates/999999",
        headers={"Authorization": f"Bearer {token}"},
    )

    # 404 confirms the request passed authentication and reached the handler.
    assert response.status_code == 404
    assert response.json()["detail"] == "Candidate not found"


def test_api_health_endpoint_is_public(client):
    response = client.get("/api/v1/health")

    assert response.status_code == 200
    assert response.json() == {"status": "ok"}