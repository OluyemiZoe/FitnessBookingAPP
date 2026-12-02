import pytest
from fastapi.testclient import TestClient
from sqlmodel import Session

from dependencies import (
    get_avatar_storage,
    get_booking_policy,
    get_notifier,
    get_payment_gateway,
    get_session
)
from main import app
from security import create_access_token
from services.avatar_storage import AvatarStorage
from services.booking_policy import BookingPolicy


@pytest.fixture
def client(database, tmp_path, notifier, gateway):
    """A test client wired to the per-test in-memory database.

    The client is deliberately not used as a context manager, so the app's
    start-up hook (which touches the real database file) does not run.
    Uploaded pictures go to a temporary folder.
    """

    def override_get_session():
        with Session(database.engine) as session:
            yield session

    app.dependency_overrides[get_session] = override_get_session
    app.dependency_overrides[get_avatar_storage] = lambda: AvatarStorage(tmp_path)

    # No real emails or payments; plans are optional unless a test turns them on.
    app.dependency_overrides[get_notifier] = lambda: notifier
    app.dependency_overrides[get_payment_gateway] = lambda: gateway
    app.dependency_overrides[get_booking_policy] = lambda: BookingPolicy(
        require_membership=False, cancel_hours=0
    )

    yield TestClient(app)

    app.dependency_overrides.clear()


@pytest.fixture
def auth():
    """Build the Authorization header for a user."""

    def _auth(user):
        return {"Authorization": f"Bearer {create_access_token(user.id)}"}

    return _auth
