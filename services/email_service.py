"""Sending email over SMTP (Python's standard library, no extra packages).

Works with any provider that offers SMTP: Gmail (with an App Password),
Brevo, Mailgun, SendGrid, Amazon SES, Resend, your own mail server...
"""

import logging
import smtplib
import ssl
from email.message import EmailMessage
from html import escape

from config import Settings

logger = logging.getLogger(__name__)


class EmailSender:

    def __init__(
        self,
        host: str | None,
        port: int,
        user: str | None,
        password: str | None,
        sender: str | None,
        security: str = "starttls",
        app_name: str = "Fitness Booking"
    ):
        self.host = host
        self.port = port
        self.user = user
        self.password = password
        self.sender = sender
        self.security = security
        self.app_name = app_name

    @classmethod
    def from_settings(cls, settings: Settings) -> "EmailSender":
        return cls(
            settings.smtp_host,
            settings.smtp_port,
            settings.smtp_user,
            settings.smtp_password,
            settings.smtp_from,
            settings.smtp_security,
            settings.app_name
        )

    @property
    def configured(self) -> bool:
        return bool(self.host and self.sender)

    def send(self, to: str, subject: str, text: str, html: str | None = None) -> bool:
        """Send one email. Returns True on success; never raises, because it
        runs after the HTTP response has already been sent."""

        if not self.configured:
            logger.warning(
                "Email is not configured (SMTP_HOST / SMTP_FROM). "
                "The email below was NOT sent. Development only!\n"
                "To: %s\nSubject: %s\n%s",
                to,
                subject,
                text
            )

            return False

        message = EmailMessage()
        message["From"] = f"{self.app_name} <{self.sender}>"
        message["To"] = to
        message["Subject"] = subject
        message.set_content(text)

        if html:
            message.add_alternative(html, subtype="html")

        try:
            context = ssl.create_default_context()

            if self.security == "ssl":
                server = smtplib.SMTP_SSL(self.host, self.port, timeout=15, context=context)
            else:
                server = smtplib.SMTP(self.host, self.port, timeout=15)

            with server:
                if self.security == "starttls":
                    server.starttls(context=context)

                if self.user and self.password:
                    server.login(self.user, self.password)

                server.send_message(message)
        except (smtplib.SMTPException, OSError):
            logger.exception("Could not send email to %s", to)

            return False

        return True

    def send_reset_code(self, to: str, name: str, code: str, ttl_minutes: int) -> bool:
        subject = f"{code} is your {self.app_name} password reset code"

        text = (
            f"Hi {name},\n\n"
            f"Your {self.app_name} password reset code is:\n\n"
            f"    {code}\n\n"
            f"It expires in {ttl_minutes} minutes. If you did not ask to reset "
            "your password, you can ignore this email: your password has not "
            "been changed.\n"
        )

        html = f"""
        <div style="font-family:Arial,sans-serif;max-width:420px;margin:auto;padding:24px;color:#1e1b4b">
          <h2 style="color:#6d28d9;margin:0 0 12px">{escape(self.app_name)}</h2>
          <p>Hi {escape(name)},</p>
          <p>Use this code to reset your password:</p>
          <p style="font-size:34px;letter-spacing:8px;font-weight:bold;background:#f5f3ff;
                    border-radius:12px;padding:16px;text-align:center;color:#6d28d9">{code}</p>
          <p style="color:#555">It expires in {ttl_minutes} minutes. If you did not ask to reset your
          password, ignore this email: your password has not been changed.</p>
        </div>
        """

        return self.send(to, subject, text, html)
