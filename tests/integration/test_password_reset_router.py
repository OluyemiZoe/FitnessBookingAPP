from dependencies import get_email_sender
from main import app
from security import verify_password
from tests.conftest import PASSWORD


class FakeSender:
    def __init__(self):
        self.sent = []

    def send_reset_code(self, to, name, code, ttl_minutes):
        self.sent.append({"to": to, "name": name, "code": code})

        return True


def use_fake_sender():
    sender = FakeSender()
    app.dependency_overrides[get_email_sender] = lambda: sender

    return sender


def test_forgot_password_emails_a_code(client, make_user):
    sender = use_fake_sender()
    make_user(email="sharon@gmail.com", name="Sharon")

    response = client.post("/auth/forgot-password", json={"email": "sharon@gmail.com"})

    assert response.status_code == 200
    assert len(sender.sent) == 1
    assert sender.sent[0]["to"] == "sharon@gmail.com"
    assert len(sender.sent[0]["code"]) == 6


def test_the_answer_is_identical_for_unknown_emails(client, make_user):
    sender = use_fake_sender()
    make_user(email="sharon@gmail.com")

    known = client.post("/auth/forgot-password", json={"email": "sharon@gmail.com"})
    unknown = client.post("/auth/forgot-password", json={"email": "nobody@gmail.com"})

    assert known.status_code == unknown.status_code == 200
    assert known.json() == unknown.json()
    assert len(sender.sent) == 1


def test_full_reset_flow_ends_with_a_working_new_password(client, make_user):
    sender = use_fake_sender()
    make_user(email="sharon@gmail.com")

    client.post("/auth/forgot-password", json={"email": "sharon@gmail.com"})
    code = sender.sent[0]["code"]

    reset = client.post(
        "/auth/reset-password",
        json={"email": "sharon@gmail.com", "code": code, "new_password": "BrandNewPass1"}
    )
    new_login = client.post("/login", json={"email": "sharon@gmail.com", "password": "BrandNewPass1"})
    old_login = client.post("/login", json={"email": "sharon@gmail.com", "password": PASSWORD})

    assert reset.status_code == 200
    assert new_login.status_code == 200
    assert old_login.status_code == 401


def test_wrong_code_is_rejected(client, make_user):
    sender = use_fake_sender()
    make_user(email="sharon@gmail.com")
    client.post("/auth/forgot-password", json={"email": "sharon@gmail.com"})
    wrong = "000000" if sender.sent[0]["code"] != "000000" else "111111"

    response = client.post(
        "/auth/reset-password",
        json={"email": "sharon@gmail.com", "code": wrong, "new_password": "BrandNewPass1"}
    )

    assert response.status_code == 400
    assert response.json()["detail"] == "Invalid or expired code"


def test_invalid_input_is_rejected(client):
    bad_code = client.post(
        "/auth/reset-password",
        json={"email": "a@gmail.com", "code": "12ab56", "new_password": "BrandNewPass1"}
    )
    short_password = client.post(
        "/auth/reset-password",
        json={"email": "a@gmail.com", "code": "123456", "new_password": "short"}
    )
    bad_email = client.post("/auth/forgot-password", json={"email": "not-an-email"})

    assert bad_code.status_code == 422
    assert short_password.status_code == 422
    assert bad_email.status_code == 422
