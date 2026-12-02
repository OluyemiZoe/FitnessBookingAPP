from dependencies import get_google_verifier
from exceptions import AuthenticationError
from main import app

CLAIMS = {
    "sub": "google-123",
    "email": "sharon@gmail.com",
    "name": "Sharon Lucy",
    "picture": "https://lh3.googleusercontent.com/a/photo"
}


class FakeVerifier:
    def __init__(self, claims=None, error=None):
        self.claims = claims
        self.error = error

    def verify(self, credential):
        if self.error:
            raise self.error

        return self.claims


def use_verifier(verifier):
    app.dependency_overrides[get_google_verifier] = lambda: verifier


def test_google_sign_in_creates_an_account_and_returns_a_token(client):
    use_verifier(FakeVerifier(CLAIMS))

    response = client.post("/auth/google", json={"credential": "x" * 30})

    assert response.status_code == 200

    data = response.json()

    assert data["user"]["email"] == "sharon@gmail.com"
    assert data["user"]["role"] == "student"
    assert data["user"]["avatar_url"] == CLAIMS["picture"]

    me = client.get("/users/me", headers={"Authorization": f"Bearer {data['access_token']}"})

    assert me.status_code == 200


def test_an_invalid_google_token_is_rejected(client):
    use_verifier(FakeVerifier(error=AuthenticationError("Invalid Google sign-in")))

    response = client.post("/auth/google", json={"credential": "x" * 30})

    assert response.status_code == 401
