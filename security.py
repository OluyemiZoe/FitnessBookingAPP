"""Password hashing and access-token helpers."""

from datetime import datetime, timedelta, timezone

import jwt
from pwdlib import PasswordHash
from pwdlib.exceptions import UnknownHashError

from config import settings

password_hash = PasswordHash.recommended()


def hash_password(password: str) -> str:
    return password_hash.hash(password)


def verify_password(password: str, hashed_password: str) -> bool:
    try:
        return password_hash.verify(password, hashed_password)
    except UnknownHashError:
        # The stored value is not a recognised hash (for example a leftover
        # plain-text password). It must never be accepted.
        return False


def create_access_token(
    user_id: int,
    expires_delta: timedelta | None = None
) -> str:
    lifetime = expires_delta or timedelta(
        minutes=settings.access_token_expire_minutes
    )

    payload = {
        "sub": str(user_id),
        "exp": datetime.now(timezone.utc) + lifetime
    }

    return jwt.encode(
        payload,
        settings.secret_key,
        algorithm=settings.algorithm
    )


def decode_access_token(token: str) -> int | None:
    """Return the user id stored in the token, or None if it is invalid."""

    try:
        payload = jwt.decode(
            token,
            settings.secret_key,
            algorithms=[settings.algorithm]
        )
    except jwt.InvalidTokenError:
        return None

    try:
        return int(payload["sub"])
    except (KeyError, TypeError, ValueError):
        return None
