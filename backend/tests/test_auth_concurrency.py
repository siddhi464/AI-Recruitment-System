from concurrent.futures import ThreadPoolExecutor
from threading import Barrier
from uuid import uuid4

from fastapi.testclient import TestClient
from sqlalchemy import delete, func, select
from sqlalchemy.orm import Session, sessionmaker
from datetime import datetime, timedelta, timezone
from app.api.v1.auth import router as auth_router
from app.database import get_db
from app.main import app
from app.models.registration_invite import RegistrationInvite
from app.models.user import User
from app.services.auth_service import hash_invitation_code


def test_same_invitation_cannot_register_two_accounts(test_engine):
    email = f"{uuid4().hex}@hcltech.com"
    code = f"concurrent-{uuid4().hex}"

    session_factory = sessionmaker(
        bind=test_engine,
        autoflush=False,
        expire_on_commit=False,
    )

    with session_factory() as db:
        db.add(
            RegistrationInvite(
                email=email,
                code_hash=hash_invitation_code(code),
                expires_at=__import__("datetime").datetime.now(
                    __import__("datetime").timezone.utc
                ).replace(microsecond=0)
                + __import__("datetime").timedelta(hours=1),
            )
        )
        db.commit()

    previous_overrides = app.dependency_overrides.copy()

    def override_get_db():
        with session_factory() as db:
            yield db

    app.dependency_overrides[get_db] = override_get_db
    start_together = Barrier(2)

    def attempt_registration():
        with TestClient(app) as client:
            start_together.wait(timeout=15)
            return client.post(
                "/api/v1/auth/register",
                json={
                    "email": email,
                    "password": "StrongPassword123!",
                    "invitation_code": code,
                },
            )

    try:
        with ThreadPoolExecutor(max_workers=2) as executor:
            responses = list(executor.map(
                lambda _: attempt_registration(),
                range(2),
            ))

        statuses = [response.status_code for response in responses]
        assert statuses.count(201) == 1
        assert sum(status in (400, 409) for status in statuses) == 1

        with session_factory() as db:
            user_count = db.scalar(
                select(func.count())
                .select_from(User)
                .where(User.email == email)
            )
            invite = db.scalar(
                select(RegistrationInvite).where(
                    RegistrationInvite.email == email
                )
            )

        assert user_count == 1
        assert invite is not None
        assert invite.used_at is not None
    finally:
        app.dependency_overrides.clear()
        app.dependency_overrides.update(previous_overrides)

        with session_factory() as db:
            db.execute(
                delete(RegistrationInvite).where(
                    RegistrationInvite.email == email
                )
            )
            db.execute(delete(User).where(User.email == email))
            db.commit()