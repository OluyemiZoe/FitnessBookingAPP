from typing import Annotated

from pydantic import BaseModel, ConfigDict, EmailStr, Field, StringConstraints

from config import MAX_PASSWORD_LENGTH, MIN_PASSWORD_LENGTH
from models.enums import UserRole

Name = Annotated[
    str,
    StringConstraints(strip_whitespace=True, min_length=1, max_length=100)
]

Password = Annotated[
    str,
    Field(min_length=MIN_PASSWORD_LENGTH, max_length=MAX_PASSWORD_LENGTH)
]


class UserCreate(BaseModel):
    """Public sign-up. The role is always student."""

    name: Name
    email: EmailStr
    password: Password


class AdminUserCreate(UserCreate):
    """Admin-only creation of an account with any role."""

    role: UserRole = UserRole.STUDENT


class UserUpdate(BaseModel):
    """Partial update: send only the fields you want to change."""

    name: Name | None = None
    email: EmailStr | None = None
    password: Password | None = None
    current_password: str | None = None
    role: UserRole | None = None


class UserRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    email: str
    role: UserRole
    avatar_url: str | None = None


class InstructorRead(BaseModel):
    """What students may see about an instructor."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    avatar_url: str | None = None


class GoogleLoginRequest(BaseModel):
    # The ID token Google gives the browser after "Sign in with Google".
    credential: str = Field(min_length=10)


class ForgotPasswordRequest(BaseModel):
    email: EmailStr


class ResetPasswordRequest(BaseModel):
    email: EmailStr
    code: Annotated[str, Field(pattern=r"^\d{6}$")]
    new_password: Password


class LoginRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=1, max_length=MAX_PASSWORD_LENGTH)


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserRead


class MessageResponse(BaseModel):
    message: str
