from pydantic import BaseModel, Field, field_validator


def normalize_hcl_email(value: str) -> str:
    value = value.strip().lower()

    if value.count("@") != 1 or any(char.isspace() for char in value):
        raise ValueError("Enter a valid email address")

    local_part, domain = value.rsplit("@", 1)

    if not local_part or "." not in domain:
        raise ValueError("Enter a valid email address")

    if domain != "hcltech.com":
        raise ValueError("Use your @hcltech.com email address")

    return value


class LoginRequest(BaseModel):
    email: str
    password: str


class RegisterRequest(BaseModel):
    email: str
    password: str = Field(min_length=12, max_length=128)
    invitation_code: str = Field(min_length=1, max_length=255)

    @field_validator("email")
    @classmethod
    def validate_email(cls, value: str) -> str:
        return normalize_hcl_email(value)


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"


class UserResponse(BaseModel):
    id: int
    email: str
    role: str
    is_active: bool

    model_config = {"from_attributes": True}


class InviteRequest(BaseModel):
    email: str
    expires_in_hours: int = Field(default=72, ge=1, le=168)

    @field_validator("email")
    @classmethod
    def validate_email(cls, value: str) -> str:
        return normalize_hcl_email(value)


class InviteResponse(BaseModel):
    email: str
    invitation_code: str
    expires_at: str