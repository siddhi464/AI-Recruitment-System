import pytest
from fastapi.testclient import TestClient

from app.main import app


client = TestClient(app)


def test_get_resume_flags():
    response = client.get("/api/v1/resumes/98/flags")

    assert response.status_code == 200

    data = response.json()

    assert data["resume_id"] == 98
    assert "flags" in data
    assert isinstance(data["flags"], list)


def test_update_flag_to_reviewed():
    response = client.patch(
        "/api/v1/resumes/flags/1",
        json={"status": "reviewed"},
    )

    assert response.status_code == 200

    data = response.json()

    assert data["id"] == 1
    assert data["resume_id"] == 98
    assert data["status"] == "reviewed"


def test_update_flag_to_dismissed():
    response = client.patch(
        "/api/v1/resumes/flags/2",
        json={"status": "dismissed"},
    )

    assert response.status_code == 200

    data = response.json()

    assert data["id"] == 2
    assert data["resume_id"] == 98
    assert data["status"] == "dismissed"


def test_invalid_flag_status():
    response = client.patch(
        "/api/v1/resumes/flags/3",
        json={"status": "open"},
    )

    assert response.status_code == 400

    data = response.json()

    assert data["detail"] == (
        "Flag status can only be updated to reviewed or dismissed"
    )


def test_nonexistent_flag():
    response = client.patch(
        "/api/v1/resumes/flags/999999",
        json={"status": "reviewed"},
    )

    assert response.status_code == 404

    data = response.json()

    assert data["detail"] == "Resume flag not found"