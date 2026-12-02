import smtplib

from services import email_service
from services.email_service import EmailSender


class FakeSMTP:
    instances = []
    fail = False

    def __init__(self, host, port, timeout=None, context=None):
        self.host, self.port = host, port
        self.calls = []
        self.sent = None
        FakeSMTP.instances.append(self)

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        return False

    def starttls(self, context=None):
        self.calls.append("starttls")

    def login(self, user, password):
        self.calls.append(("login", user, password))

    def send_message(self, message):
        if FakeSMTP.fail:
            raise smtplib.SMTPException("boom")

        self.sent = message


def make_sender(**overrides):
    values = dict(
        host="smtp.test", port=587, user="mailer", password="secret",
        sender="no-reply@gym.test", security="starttls", app_name="Fitness Booking"
    )
    values.update(overrides)

    return EmailSender(**values)


def reset_fake(monkeypatch):
    FakeSMTP.instances, FakeSMTP.fail = [], False
    monkeypatch.setattr(email_service.smtplib, "SMTP", FakeSMTP)
    monkeypatch.setattr(email_service.smtplib, "SMTP_SSL", FakeSMTP)


def test_the_reset_email_contains_the_code(monkeypatch):
    reset_fake(monkeypatch)

    sent = make_sender().send_reset_code("sharon@gmail.com", "Sharon", "482913", 10)

    message = FakeSMTP.instances[0].sent

    assert sent is True
    assert message["To"] == "sharon@gmail.com"
    assert "482913" in message["Subject"]
    assert "482913" in message.get_body(("plain",)).get_content()
    assert "482913" in message.get_body(("html",)).get_content()
    assert "10 minutes" in message.get_body(("plain",)).get_content()


def test_it_uses_tls_and_logs_in(monkeypatch):
    reset_fake(monkeypatch)

    make_sender().send("a@b.com", "Hi", "Hello")

    assert FakeSMTP.instances[0].calls == ["starttls", ("login", "mailer", "secret")]


def test_a_failing_mail_server_never_crashes_the_request(monkeypatch):
    reset_fake(monkeypatch)
    FakeSMTP.fail = True

    assert make_sender().send("a@b.com", "Hi", "Hello") is False


def test_without_configuration_nothing_is_sent(monkeypatch):
    reset_fake(monkeypatch)

    sender = make_sender(host=None)

    assert sender.configured is False
    assert sender.send("a@b.com", "Hi", "Hello") is False
    assert FakeSMTP.instances == []


def test_html_in_a_name_is_escaped(monkeypatch):
    reset_fake(monkeypatch)

    make_sender().send_reset_code("a@b.com", "<script>x</script>", "123456", 10)

    html = FakeSMTP.instances[0].sent.get_body(("html",)).get_content()

    assert "<script>" not in html
