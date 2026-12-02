from typing import Annotated

from fastapi import APIRouter, BackgroundTasks, Depends, status
from fastapi.security import OAuth2PasswordRequestForm

from config import settings
from dependencies import (
    EmailSenderDep,
    GoogleVerifierDep,
    PasswordResetServiceDep,
    UserServiceDep
)
from schemas.user_schema import (
    ForgotPasswordRequest,
    GoogleLoginRequest,
    LoginRequest,
    MessageResponse,
    ResetPasswordRequest,
    TokenResponse,
    UserCreate,
    UserRead
)

router = APIRouter(tags=["Authentication"])


@router.post(
    "/register",
    response_model=UserRead,
    status_code=status.HTTP_201_CREATED
)
def register(payload: UserCreate, user_service: UserServiceDep):
    """Create a student account."""

    return user_service.register(
        payload.name,
        payload.email,
        payload.password
    )


@router.post("/login", response_model=TokenResponse)
def login(payload: LoginRequest, user_service: UserServiceDep):
    """Exchange an email and password for an access token."""

    user, token = user_service.login(payload.email, payload.password)

    return TokenResponse(
        access_token=token,
        user=UserRead.model_validate(user)
    )


@router.post("/token", response_model=TokenResponse, include_in_schema=False)
def token(
    form: Annotated[OAuth2PasswordRequestForm, Depends()],
    user_service: UserServiceDep
):
    """Form-encoded login used by the Swagger UI "Authorize" button."""

    user, access_token = user_service.login(form.username, form.password)

    return TokenResponse(
        access_token=access_token,
        user=UserRead.model_validate(user)
    )


@router.post("/auth/google", response_model=TokenResponse)
def login_with_google(
    payload: GoogleLoginRequest,
    verifier: GoogleVerifierDep,
    user_service: UserServiceDep
):
    """Sign in or sign up with a Google ID token (from the Google button)."""

    claims = verifier.verify(payload.credential)
    user, token = user_service.login_with_google(claims)

    return TokenResponse(access_token=token, user=UserRead.model_validate(user))


@router.post("/auth/forgot-password", response_model=MessageResponse)
def forgot_password(
    payload: ForgotPasswordRequest,
    background_tasks: BackgroundTasks,
    reset_service: PasswordResetServiceDep,
    email_sender: EmailSenderDep
):
    """Email a 6-digit reset code. The answer is the same whether or not the
    email is registered, so this cannot be used to discover accounts."""

    result = reset_service.request_reset(payload.email)

    if result is not None:
        user, code = result

        # Sent after the response, so the page answers instantly.
        background_tasks.add_task(
            email_sender.send_reset_code,
            user.email,
            user.name,
            code,
            settings.reset_code_ttl_minutes
        )

    return MessageResponse(
        message="If that email is registered, a reset code has been sent."
    )


@router.post("/auth/reset-password", response_model=MessageResponse)
def reset_password(
    payload: ResetPasswordRequest,
    reset_service: PasswordResetServiceDep
):
    """Set a new password using the emailed code."""

    reset_service.reset_password(payload.email, payload.code, payload.new_password)

    return MessageResponse(message="Your password has been reset. You can log in now.")


@router.post("/logout", response_model=MessageResponse)
def logout():
    """Access tokens are stateless: the client logs out by discarding its
    token, which also expires on its own."""

    return MessageResponse(message="Logged out successfully")
