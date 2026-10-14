from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.database import get_db
from app.dependencies.auth import get_current_user, require_admin
from app.models.registration_invite import RegistrationInvite
from app.models.user import User
from app.schemas.auth import (
    InviteRequest,
    InviteResponse,
    LoginRequest,
    RegisterRequest,
    TokenResponse,
    UserResponse,
)
from app.services.auth_service import (
    create_access_token,
    generate_invitation_code,
    hash_invitation_code,
    hash_password,
    verify_password,
)

router = APIRouter(prefix="/auth", tags=["Authentication"])


@router.post("/login", response_model=TokenResponse)
def login(data: LoginRequest, db: Session = Depends(get_db)):
    email = data.email.strip().lower()

    user = db.scalar(select(User).where(User.email == email))

    if (
        user is None
        or not user.is_active
        or not verify_password(data.password, user.password_hash)
    ):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password",
        )

    return TokenResponse(access_token=create_access_token(user.id))


@router.post(
    "/register",
    response_model=UserResponse,
    status_code=status.HTTP_201_CREATED,
)
def register(data: RegisterRequest, db: Session = Depends(get_db)):
    email = data.email

    invite = db.scalar(
        select(RegistrationInvite).where(
            RegistrationInvite.email == email,
            RegistrationInvite.code_hash
            == hash_invitation_code(data.invitation_code),
            RegistrationInvite.used_at.is_(None),
        )
    )

    now = datetime.now(timezone.utc)

    if invite is None or invite.expires_at <= now:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid, expired, or already used invitation",
        )

    if db.scalar(select(User.id).where(User.email == email)) is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="An account with this email already exists",
        )

    user = User(
        email=email,
        password_hash=hash_password(data.password),
        role="recruiter",
        is_active=True,
    )

    try:
        invite.used_at = now
        db.add(user)
        db.commit()
        db.refresh(user)
    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Account could not be created; check whether it already exists",
        )

    return user


@router.get("/me", response_model=UserResponse)
def get_me(current_user: User = Depends(get_current_user)):
    return current_user


@router.post("/invites", response_model=InviteResponse)
def create_invite(
    data: InviteRequest,
    db: Session = Depends(get_db),
    admin: User = Depends(require_admin),
):
    email = data.email

    if db.scalar(select(User.id).where(User.email == email)) is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="An account with this email already exists",
        )

    now = datetime.now(timezone.utc)
    code = generate_invitation_code()
    expires_at = now + timedelta(hours=data.expires_in_hours)

    invite = RegistrationInvite(
        email=email,
        code_hash=hash_invitation_code(code),
        created_by=admin.id,
        expires_at=expires_at,
    )

    db.add(invite)
    db.commit()

    # The raw invitation code is returned only once.
    return InviteResponse(
        email=email,
        invitation_code=code,
        expires_at=expires_at.isoformat(),
    )