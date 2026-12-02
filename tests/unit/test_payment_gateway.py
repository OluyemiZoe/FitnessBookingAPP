import hashlib
import hmac
import json
import urllib.error

import pytest

from exceptions import BadRequestError
from services import payment_gateway
from services.notifier import Notifier, describe_session, money
from services.payment_gateway import PaystackGateway


def sign(secret, body):
    return hmac.new(secret.encode(), body, hashlib.sha512).hexdigest()


def test_webhook_signatures_are_checked():
    gateway = PaystackGateway("sk_test")
    body = b'{"event":"charge.success"}'

    assert gateway.valid_signature(body, sign("sk_test", body))
    assert not gateway.valid_signature(body, sign("other_key", body))
    assert not gateway.valid_signature(body + b" ", sign("sk_test", body))
    assert not gateway.valid_signature(body, None)
    assert not PaystackGateway(None).valid_signature(body, sign("sk_test", body))


def test_nothing_is_sent_without_a_key():
    gateway = PaystackGateway(None)

    assert not gateway.configured

    with pytest.raises(BadRequestError):
        gateway.verify("ref")


class FakeResponse:
    def __init__(self, payload):
        self.payload = payload

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        return False

    def read(self):
        return json.dumps(self.payload).encode()


def test_paystack_replies_are_understood(monkeypatch):
    seen = []

    def fake_urlopen(request, timeout=None):
        seen.append(request)

        if request.full_url.endswith("/transaction/initialize"):
            return FakeResponse({"status": True, "data": {"authorization_url": "https://pay/x", "reference": "r1"}})

        return FakeResponse({"status": True, "data": {"status": "success", "amount": 500000, "currency": "NGN"}})

    monkeypatch.setattr(payment_gateway.urllib.request, "urlopen", fake_urlopen)
    gateway = PaystackGateway("sk_test")

    url = gateway.initialize("a@b.com", 500000, "r1", "http://site/callback")
    result = gateway.verify("r1")

    assert url == "https://pay/x"
    assert result == {"status": "success", "amount": 500000, "currency": "NGN"}
    assert seen[0].get_header("Authorization") == "Bearer sk_test"
    assert json.loads(seen[0].data)["amount"] == 500000


def test_network_trouble_becomes_a_friendly_error(monkeypatch):
    def broken(request, timeout=None):
        raise urllib.error.URLError("offline")

    monkeypatch.setattr(payment_gateway.urllib.request, "urlopen", broken)

    with pytest.raises(BadRequestError):
        PaystackGateway("sk_test").verify("r1")


def test_a_refusal_from_paystack_is_reported(monkeypatch):
    monkeypatch.setattr(
        payment_gateway.urllib.request,
        "urlopen",
        lambda request, timeout=None: FakeResponse({"status": False, "message": "Invalid key"})
    )

    with pytest.raises(BadRequestError) as error:
        PaystackGateway("sk_test").verify("r1")

    assert error.value.detail == "Invalid key"


# ---------------------------------------------------------------- notifier

def test_sessions_and_money_are_described_clearly(make_class):
    from datetime import date, time

    evening = make_class("Evening Yoga", start_time=time(18, 30))

    assert describe_session(evening, date(2030, 1, 7)) == "Evening Yoga on Monday 7 January 2030 at 6:30 PM"
    assert money(1_800_000) == "NGN 18,000.00"


class FakeSender:
    def __init__(self):
        self.calls = []

    def send(self, to, subject, text, html=None):
        self.calls.append((to, subject, text, html))


class FakeExecutor:
    def __init__(self):
        self.submitted = []

    def submit(self, function, *args):
        self.submitted.append((function, args))


def test_emails_go_through_the_background_executor():
    sender, executor = FakeSender(), FakeExecutor()
    notifier = Notifier(sender, executor)

    class User:
        name, email = "Sharon", "sharon@gmail.com"

    from datetime import date

    notifier.payment_receipt(User, "Monthly 12", 1_800_000, date(2030, 2, 1))

    assert sender.calls == []  # nothing sent on the request thread
    assert len(executor.submitted) == 1

    function, args = executor.submitted[0]
    function(*args)

    assert sender.calls[0][0] == "sharon@gmail.com"
    assert "NGN 18,000.00" in sender.calls[0][2]


def test_without_a_sender_nothing_happens():
    class User:
        name, email = "Sharon", "sharon@gmail.com"

    from datetime import date

    Notifier(None).payment_receipt(User, "Plan", 100, date(2030, 1, 1))
