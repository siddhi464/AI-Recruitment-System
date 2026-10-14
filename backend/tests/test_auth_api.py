from datetime import datetime, timedelta, timezone

import jwt
import pytest
from sqlalchemy import select

from app.services.auth_service import (
    create_access_token,
    hash_invitation_code,
)


def test_login_with_valid_credentials_returns_token(client, make_user):
    user = make_user(
        email="valid-login@hcltech.com",
        password="TestPassword123!",
    )

    response = client.post(
        "/api/v1/auth/login",
        json={
            "email": user.email,
            "password": "TestPassword123!",
        },
    )

    assert response.status_code == 200
    token = response.json()["access_token"]
    assert token
    assert jwt.decode(
        token,
        options={"verify_signature": False},
        algorithms=["HS256"],
    )["sub"] == str(user.id)


def test_login_with_wrong_password_fails(client, make_user):
    make_user(email="wrong-password@hcltech.com")

    response = client.post(
        "/api/v1/auth/login",
        json={
            "email": "wrong-password@hcltech.com",
            "password": "NotThePassword123!",
        },
    )

    assert response.status_code == 401


def test_login_with_unknown_email_fails(client):
    response = client.post(
        "/api/v1/auth/login",
        json={
            "email": "unknown@hcltech.com",
            "password": "TestPassword123!",
        },
    )

    assert response.status_code == 401


def test_inactive_user_cannot_log_in(client, make_user):
    make_user(
        email="inactive-login@hcltech.com",
        password="TestPassword123!",
        is_active=False,
    )

    response = client.post(
        "/api/v1/auth/login",
        json={
            "email": "inactive-login@hcltech.com",
            "password": "TestPassword123!",
        },
    )

    assert response.status_code == 401


def test_valid_token_returns_current_user(client, make_user):
    user = make_user(email="current-user@hcltech.com")
    token = create_access_token(user.id)

    response = client.get(
        "/api/v1/auth/me",
        headers={"Authorization": f"Bearer {token}"},
    )

    assert response.status_code == 200
    assert response.json()["id"] == user.id
    assert response.json()["email"] == user.email


def test_malformed_token_is_rejected_by_api(client):
    response = client.get(
        "/api/v1/auth/me",
        headers={"Authorization": "Bearer not-a-valid-jwt"},
    )

    assert response.status_code == 401


def test_expired_token_is_rejected_by_api(client, make_user):
    user = make_user()
    now = datetime.now(timezone.utc)
    expired_token = jwt.encode(
        {
            "sub": str(user.id),
            "iat": now - timedelta(hours=1),
            "exp": now - timedelta(minutes=1),
        },
        "test-only-jwt-secret-never-use-outside-tests-123",
        algorithm="HS256",
    )

    response = client.get(
        "/api/v1/auth/me",
        headers={"Authorization": f"Bearer {expired_token}"},
    )

    assert response.status_code == 401


def test_inactive_user_cannot_use_token(client, make_user):
    user = make_user(is_active=False)
    token = create_access_token(user.id)

    response = client.get(
        "/api/v1/auth/me",
        headers={"Authorization": f"Bearer {token}"},
    )

    assert response.status_code == 401


def test_registration_with_valid_invitation_succeeds(
    client,
    db_session,
    make_invite,
):
    email = "new-recruiter@hcltech.com"
    code = "valid-registration-code"
    invite = make_invite(email=email, code=code)

    response = client.post(
        "/api/v1/auth/register",
        json={
            "email": email,
            "password": "StrongPassword123!",
            "invitation_code": code,
        },
    )

    assert response.status_code == 201
    assert response.json()["email"] == email

    db_session.refresh(invite)
    assert invite.used_at is not None
    assert invite.code_hash != code


@pytest.mark.parametrize("case", ["invalid", "expired", "used"])
def test_registration_rejects_invalid_expired_or_used_invitation(
    client,
    make_invite,
    case,
):
    email = f"{case}-invite@hcltech.com"
    code = f"{case}-invite-code"

    if case == "invalid":
        make_invite(email=email, code="some-other-code")
        submitted_code = code
    elif case == "expired":
        make_invite(
            email=email,
            code=code,
            expires_at=datetime.now(timezone.utc) - timedelta(hours=1),
        )
        submitted_code = code
    else:
        make_invite(
            email=email,
            code=code,
            used_at=datetime.now(timezone.utc),
        )
        submitted_code = code

    response = client.post(
        "/api/v1/auth/register",
        json={
            "email": email,
            "password": "StrongPassword123!",
            "invitation_code": submitted_code,
        },
    )

    assert response.status_code == 400


def test_registration_rejects_duplicate_email(
    client,
    make_user,
    make_invite,
):
    email = "duplicate@hcltech.com"
    code = "duplicate-email-invite"

    make_user(email=email)
    make_invite(email=email, code=code)

    response = client.post(
        "/api/v1/auth/register",
        json={
            "email": email,
            "password": "StrongPassword123!",
            "invitation_code": code,
        },
    )

    assert response.status_code == 409


def test_recruiter_cannot_create_invitation(client, make_user):
    recruiter = make_user(role="recruiter")
    token = create_access_token(recruiter.id)

    response = client.post(
        "/api/v1/auth/invites",
        headers={"Authorization": f"Bearer {token}"},
        json={"email": "invitee@hcltech.com"},
    )

    assert response.status_code == 403


def test_admin_can_create_invitation(client, db_session, make_user):
    admin = make_user(role="admin")
    token = create_access_token(admin.id)
    email = "admin-created-invite@hcltech.com"

    response = client.post(
        "/api/v1/auth/invites",
        headers={"Authorization": f"Bearer {token}"},
        json={"email": email},
    )

    assert response.status_code == 200
    assert response.json()["email"] == email

    from app.models.registration_invite import RegistrationInvite

    invite = db_session.scalar(
        select(RegistrationInvite).where(
            RegistrationInvite.email == email
        )
    )
    assert invite is not None
    assert invite.code_hash == hash_invitation_code(
        response.json()["invitation_code"]
    )

def test_token_with_invalid_signature_is_rejected(client, make_user):
    user = make_user()
    now = datetime.now(timezone.utc)

    token = jwt.encode(
        {
            "sub": str(user.id),
            "iat": now,
            "exp": now + timedelta(minutes=5),
        },
        "different-test-secret-that-is-not-the-configured-secret",
        algorithm="HS256",
    )

    response = client.get(
        "/api/v1/auth/me",
        headers={"Authorization": f"Bearer {token}"},
    )

    assert response.status_code == 401

def test_deleted_user_cannot_use_token(client, db_session, make_user):
    user = make_user()
    token = create_access_token(user.id)

    db_session.delete(user)
    db_session.flush()

    response = client.get(
        "/api/v1/auth/me",
        headers={"Authorization": f"Bearer {token}"},
    )

    assert response.status_code == 401


@pytest.mark.parametrize(
    "email",
    [
        "person@gmail.com",
        "person@hcltech.com.attacker.test",
        "person@sub.hcltech.com",
    ],
)
def test_registration_rejects_non_hcl_email(client, email):
    response = client.post(
        "/api/v1/auth/register",
        json={
            "email": email,
            "password": "StrongPassword123!",
            "invitation_code": "unused-code",
        },
    )

    assert response.status_code == 422


def test_registration_normalizes_uppercase_hcl_email(
    client,
    make_invite,
):
    email = "new-upper-case@hcltech.com"
    make_invite(email=email, code="uppercase-email-code")

    response = client.post(
        "/api/v1/auth/register",
        json={
            "email": "New-Upper-Case@HCLTECH.COM",
            "password": "StrongPassword123!",
            "invitation_code": "uppercase-email-code",
        },
    )

    assert response.status_code == 201
    assert response.json()["email"] == email


def test_admin_cannot_invite_non_hcl_email(client, make_user):
    admin = make_user(role="admin")
    token = create_access_token(admin.id)

    response = client.post(
        "/api/v1/auth/invites",
        headers={"Authorization": f"Bearer {token}"},
        json={"email": "person@gmail.com"},
    )

    assert response.status_code == 422