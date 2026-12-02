"""Talking to Paystack (https://paystack.com), using only the standard library."""

import hashlib
import hmac
import json
import logging
import urllib.error
import urllib.request

from exceptions import BadRequestError

logger = logging.getLogger(__name__)


class PaystackGateway:
    BASE_URL = "https://api.paystack.co"

    def __init__(self, secret_key: str | None):
        self.secret_key = secret_key

    @property
    def configured(self) -> bool:
        return bool(self.secret_key)

    def initialize(
        self,
        email: str,
        amount_kobo: int,
        reference: str,
        callback_url: str,
        currency: str = "NGN",
        metadata: dict | None = None
    ) -> str:
        """Start a payment. Returns the Paystack page to send the person to."""

        data = self._request(
            "POST",
            "/transaction/initialize",
            {
                "email": email,
                "amount": amount_kobo,
                "reference": reference,
                "callback_url": callback_url,
                "currency": currency,
                "metadata": metadata or {}
            }
        )

        return data["authorization_url"]

    def verify(self, reference: str) -> dict:
        """Ask Paystack what really happened to a payment.

        Returns {"status": "success" | "failed" | "abandoned" | ..., "amount": kobo,
        "currency": "NGN"}. We never trust the browser's word that it was paid.
        """

        data = self._request("GET", f"/transaction/verify/{reference}")

        return {
            "status": data.get("status"),
            "amount": data.get("amount"),
            "currency": data.get("currency")
        }

    def valid_signature(self, raw_body: bytes, signature: str | None) -> bool:
        """Is this webhook really from Paystack? (HMAC-SHA512 of the body.)"""

        if not self.secret_key or not signature:
            return False

        expected = hmac.new(
            self.secret_key.encode(),
            raw_body,
            hashlib.sha512
        ).hexdigest()

        return hmac.compare_digest(expected, signature)

    def _request(self, method: str, path: str, payload: dict | None = None) -> dict:
        if not self.configured:
            raise BadRequestError(
                "Online payments are not set up yet. "
                "Ask the gym to activate your plan."
            )

        request = urllib.request.Request(
            self.BASE_URL + path,
            method=method,
            data=json.dumps(payload).encode() if payload is not None else None,
            headers={
                "Authorization": f"Bearer {self.secret_key}",
                "Content-Type": "application/json"
            }
        )

        try:
            with urllib.request.urlopen(request, timeout=20) as response:
                body = json.loads(response.read().decode())
        except (urllib.error.URLError, TimeoutError, ValueError) as error:
            logger.exception("Paystack request failed: %s %s", method, path)

            raise BadRequestError(
                "Could not reach the payment provider. Please try again."
            ) from error

        if not body.get("status"):
            raise BadRequestError(body.get("message") or "The payment provider refused the request")

        return body["data"]
