"""Application settings.

Everything is read from environment variables (see ``.env.example``) so the
same code can run on a laptop, in CI and in production without edits.
"""

import logging
import os
import secrets
from dataclasses import dataclass
from pathlib import Path

logger = logging.getLogger(__name__)

BASE_DIR = Path(__file__).resolve().parent

# Anchored to the project folder so the database is the same file no matter
# which directory the app is started from.
DEFAULT_DATABASE_URL = f"sqlite:///{(BASE_DIR / 'fitness.db').as_posix()}"
DEFAULT_CORS_ORIGINS = "http://localhost:3000,http://localhost:5173"

MAX_AVATAR_BYTES = 2 * 1024 * 1024  # 2 MB

MIN_PASSWORD_LENGTH = 8
MAX_PASSWORD_LENGTH = 128


def _split_csv(value: str) -> list[str]:
    return [item.strip() for item in value.split(",") if item.strip()]


@dataclass(frozen=True)
class Settings:
    database_url: str
    secret_key: str
    algorithm: str
    access_token_expire_minutes: int
    cors_origins: list[str]
    admin_name: str
    admin_email: str | None
    admin_password: str | None
    timezone: str
    google_client_id: str | None
    media_dir: Path
    app_name: str
    reset_code_ttl_minutes: int
    smtp_host: str | None
    smtp_port: int
    smtp_user: str | None
    smtp_password: str | None
    smtp_from: str | None
    smtp_security: str  # "starttls", "ssl" or "none"
    frontend_url: str
    paystack_secret_key: str | None
    currency: str
    require_membership: bool
    cancel_hours: int
    reminders_enabled: bool
    reminder_hours: int


def _int_env(name: str, default: int) -> int:
    try:
        return int(os.environ.get(name, str(default)))
    except ValueError as error:
        raise RuntimeError(f"{name} must be a whole number") from error


def _bool_env(name: str, default: bool) -> bool:
    value = os.environ.get(name)

    if value is None:
        return default

    return value.strip().lower() in ("1", "true", "yes", "on")


def load_settings() -> Settings:
    secret_key = os.environ.get("SECRET_KEY")

    if not secret_key:
        # Safe for local development, but every restart invalidates all
        # issued tokens, so production must set SECRET_KEY explicitly.
        secret_key = secrets.token_urlsafe(48)
        logger.warning(
            "SECRET_KEY is not set; using a temporary random key. "
            "Set SECRET_KEY in your environment for any real deployment."
        )

    try:
        expire_minutes = int(
            os.environ.get("ACCESS_TOKEN_EXPIRE_MINUTES", "60")
        )
    except ValueError as error:
        raise RuntimeError(
            "ACCESS_TOKEN_EXPIRE_MINUTES must be a whole number"
        ) from error

    return Settings(
        database_url=os.environ.get("DATABASE_URL", DEFAULT_DATABASE_URL),
        secret_key=secret_key,
        algorithm="HS256",
        access_token_expire_minutes=expire_minutes,
        cors_origins=_split_csv(
            os.environ.get("CORS_ORIGINS", DEFAULT_CORS_ORIGINS)
        ),
        admin_name=os.environ.get("ADMIN_NAME", "Administrator"),
        admin_email=os.environ.get("ADMIN_EMAIL") or None,
        admin_password=os.environ.get("ADMIN_PASSWORD") or None,
        # The gym's local time zone: decides when a session has ended.
        timezone=os.environ.get("TIMEZONE", "Africa/Lagos"),
        google_client_id=os.environ.get("GOOGLE_CLIENT_ID") or None,
        # Where uploaded profile pictures are stored.
        media_dir=Path(os.environ.get("MEDIA_DIR", str(BASE_DIR / "uploads"))),
        app_name=os.environ.get("APP_NAME", "Fitness Booking"),
        reset_code_ttl_minutes=_int_env("RESET_CODE_TTL_MINUTES", 10),
        # Outgoing email (for password reset codes). Leave SMTP_HOST empty to
        # print codes in the server log instead: development only.
        smtp_host=os.environ.get("SMTP_HOST") or None,
        smtp_port=_int_env("SMTP_PORT", 587),
        smtp_user=os.environ.get("SMTP_USER") or None,
        smtp_password=os.environ.get("SMTP_PASSWORD") or None,
        smtp_from=os.environ.get("SMTP_FROM") or os.environ.get("SMTP_USER") or None,
        smtp_security=os.environ.get("SMTP_SECURITY", "starttls").lower(),
        # Where the website lives (Paystack sends people back here after paying).
        frontend_url=os.environ.get("FRONTEND_URL", "http://localhost:5173").rstrip("/"),
        paystack_secret_key=os.environ.get("PAYSTACK_SECRET_KEY") or None,
        currency=os.environ.get("CURRENCY", "NGN").upper(),
        # True: students need an active plan to book (bookings are then
        # accepted automatically). False: the old "admin approves" flow.
        require_membership=_bool_env("REQUIRE_MEMBERSHIP", True),
        # Cancel at least this many hours before the class to get the class
        # credit back.
        cancel_hours=_int_env("CANCEL_HOURS", 2),
        reminders_enabled=_bool_env("REMINDERS_ENABLED", True),
        reminder_hours=_int_env("REMINDER_HOURS", 24),
    )


settings = load_settings()
