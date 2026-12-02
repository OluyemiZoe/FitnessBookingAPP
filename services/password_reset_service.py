import hmac
import hashlib
import secrets
from datetime import timedelta

import clock
from config import settings
from exceptions import BadRequestError
from models.password_reset_model import PasswordReset
from models.user_model import User
from security import hash_password
from services.user_service import normalize_email, validate_password

MAX_ATTEMPTS = 5            # wrong guesses allowed per code
RESEND_SECONDS = 60         # wait between two code requests
MAX_REQUESTS_PER_HOUR = 5

INVALID_CODE = "Invalid or expired code"


def hash_code(user_id: int, code: str) -> str:
    # Keyed with the server secret, so a leaked table cannot be brute-forced
    # offline (a 6-digit code would otherwise fall instantly).
    return hmac.new(
        settings.secret_key.encode(),
        f"{user_id}:{code}".encode(),
        hashlib.sha256
    ).hexdigest()


class PasswordResetService:
    """Forgot-password flow: email a code, then accept it with a new password."""

    def __init__(self, user_repository, reset_repository, ttl_minutes: int | None = None):
        self.user_repository = user_repository
        self.reset_repository = reset_repository
        self.ttl = timedelta(minutes=ttl_minutes or settings.reset_code_ttl_minutes)

    def request_reset(self, email: str) -> tuple[User, str] | None:
        """Create a code for this email, or return None.

        None means "nothing to send": the email is unknown, or the person is
        asking too often. The caller answers identically in every case, so
        nobody can use this to find out which emails are registered.
        """

        user = self.user_repository.find_by_email(normalize_email(email))

        if user is None:
            return None

        now = clock.now()

        # Housekeeping: forget codes older than a day.
        self.reset_repository.delete_older_than(now - timedelta(days=1))

        previous = self.reset_repository.find_by_user(user.id)
        last_hour = [r for r in previous if r.created_at > now - timedelta(hours=1)]

        if len(last_hour) >= MAX_REQUESTS_PER_HOUR:
            return None

        if any(r.created_at > now - timedelta(seconds=RESEND_SECONDS) for r in last_hour):
            return None

        # Only the newest code may work: kill the older ones.
        for old in previous:
            old.attempts = MAX_ATTEMPTS
            self.reset_repository.save(old, commit=False)

        code = f"{secrets.randbelow(10 ** 6):06d}"

        self.reset_repository.save(
            PasswordReset(
                user_id=user.id,
                code_hash=hash_code(user.id, code),
                created_at=now,
                expires_at=now + self.ttl,
                attempts=0
            )
        )

        return user, code

    def reset_password(self, email: str, code: str, new_password: str) -> None:
        validate_password(new_password)

        user = self.user_repository.find_by_email(normalize_email(email))

        # One message for every failure: unknown email, wrong code, expired
        # code, too many tries. It tells an attacker nothing.
        if user is None:
            raise BadRequestError(INVALID_CODE)

        latest = self.reset_repository.find_latest_for_user(user.id)

        if (
            latest is None
            or latest.expires_at <= clock.now()
            or latest.attempts >= MAX_ATTEMPTS
        ):
            raise BadRequestError(INVALID_CODE)

        if not hmac.compare_digest(latest.code_hash, hash_code(user.id, code.strip())):
            latest.attempts += 1
            self.reset_repository.save(latest)

            raise BadRequestError(INVALID_CODE)

        # Correct: change the password and use up every code, in one commit.
        user.hashed_password = hash_password(new_password)
        self.user_repository.save(user, commit=False)
        self.reset_repository.delete_by_user(user.id)
