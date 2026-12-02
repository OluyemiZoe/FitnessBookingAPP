"""Verifies the ID token Google hands to the browser after "Sign in with Google"."""

from config import settings
from exceptions import AuthenticationError, BadRequestError


class GoogleTokenVerifier:

    def __init__(self, client_id: str | None):
        self.client_id = client_id

    def verify(self, credential: str) -> dict:
        """Return Google's verified claims (sub, email, name, picture...)."""

        if not self.client_id:
            raise BadRequestError("Google sign-in is not configured on this server")

        try:
            from google.auth.transport import requests as google_requests
            from google.oauth2 import id_token

            claims = id_token.verify_oauth2_token(
                credential,
                google_requests.Request(),
                self.client_id
            )
        except ValueError as error:
            # Bad signature, expired, or issued for a different app.
            raise AuthenticationError("Invalid Google sign-in") from error

        if not claims.get("email_verified"):
            raise AuthenticationError("Your Google email address is not verified")

        return claims


google_verifier = GoogleTokenVerifier(settings.google_client_id)
