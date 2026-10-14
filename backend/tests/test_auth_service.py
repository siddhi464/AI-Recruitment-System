import jwt
import pytest

from app.services.auth_service import (
    create_access_token,
    decode_access_token,
    generate_invitation_code,
    hash_invitation_code,
    hash_password,
    verify_password,
)


def test_password_hash_verifies_password():
    password = "TestPassword123!"
    hashed = hash_password(password)

    assert hashed != password
    assert verify_password(password, hashed)
    assert not verify_password("WrongPassword123!", hashed)


def test_invitation_code_is_hashed():
    code = generate_invitation_code()

    assert code
    assert hash_invitation_code(code) != code
    assert hash_invitation_code(code) == hash_invitation_code(code)


def test_access_token_contains_user_id():
    token = create_access_token(user_id=42)

    assert decode_access_token(token)["sub"] == "42"


def test_malformed_token_is_rejected():
    with pytest.raises(jwt.InvalidTokenError):
        decode_access_token("not-a-valid-jwt")