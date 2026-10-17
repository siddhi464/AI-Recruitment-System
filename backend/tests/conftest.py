import os
from datetime import datetime, timedelta, timezone
from pathlib import Path
from uuid import uuid4

import pytest
from dotenv import dotenv_values
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.engine import make_url
from sqlalchemy.orm import Session
from app.models.candidate import Candidate
from app.database import DATABASE_URL, get_db
from app.models.base import Base
from app.models.registration_invite import RegistrationInvite
from app.models.user import User
from app.services.auth_service import hash_invitation_code, hash_password
from app.models.candidate_external_identity import CandidateExternalIdentity

TEST_ENV_PATH = Path(__file__).resolve().parents[1] / ".env.test"
TEST_DATABASE_URL = (
    os.getenv("TEST_DATABASE_URL")
    or dotenv_values(TEST_ENV_PATH).get("TEST_DATABASE_URL")
)

if not TEST_DATABASE_URL:
    raise RuntimeError(
        "TEST_DATABASE_URL is missing. Set it in backend/.env.test."
    )

test_url = make_url(TEST_DATABASE_URL)

if test_url.database != "ai_recruitment_test":
    raise RuntimeError(
        "Tests are allowed to use only the ai_recruitment_test database."
    )

if test_url.database == DATABASE_URL.database:
    raise RuntimeError(
        "The test database matches the configured application database."
    )

TEST_TABLES = [
    User.__table__,
    RegistrationInvite.__table__,
    Candidate.__table__,
    CandidateExternalIdentity.__table__,
]
TEST_JWT_SECRET = "test-only-jwt-secret-never-use-outside-tests-123"


@pytest.fixture(scope="session")
def test_engine():
    engine = create_engine(TEST_DATABASE_URL)
    Base.metadata.create_all(engine, tables=TEST_TABLES)

    yield engine

    engine.dispose()


@pytest.fixture
def db_session(test_engine):
    connection = test_engine.connect()
    outer_transaction = connection.begin()
    session = Session(
        bind=connection,
        join_transaction_mode="create_savepoint",
    )

    try:
        yield session
    finally:
        session.close()
        outer_transaction.rollback()
        connection.close()


@pytest.fixture
def client(db_session):
    from app.main import app

    previous_overrides = app.dependency_overrides.copy()

    def override_get_db():
        yield db_session

    app.dependency_overrides[get_db] = override_get_db

    try:
        with TestClient(app) as test_client:
            yield test_client
    finally:
        app.dependency_overrides.clear()
        app.dependency_overrides.update(previous_overrides)


@pytest.fixture(autouse=True)
def test_jwt_secret(monkeypatch):
    monkeypatch.setenv("JWT_SECRET_KEY", TEST_JWT_SECRET)


@pytest.fixture
def make_user(db_session):
    def factory(
        *,
        email=None,
        password="TestPassword123!",
        role="recruiter",
        is_active=True,
    ):
        user = User(
            email=email or f"{uuid4().hex}@example.test",
            password_hash=hash_password(password),
            role=role,
            is_active=is_active,
        )
        db_session.add(user)
        db_session.flush()
        return user

    return factory


@pytest.fixture
def make_invite(db_session):
    def factory(
        *,
        email=None,
        code="test-invitation-code",
        expires_at=None,
        used_at=None,
    ):
        invite = RegistrationInvite(
            email=email or f"{uuid4().hex}@example.test",
            code_hash=hash_invitation_code(code),
            expires_at=expires_at
            or datetime.now(timezone.utc) + timedelta(hours=1),
            used_at=used_at,
        )
        db_session.add(invite)
        db_session.flush()
        return invite

    return factory