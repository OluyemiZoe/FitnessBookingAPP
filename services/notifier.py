"""Emails about bookings and payments.

Sending happens on a background thread, so a slow mail server never slows a
request down, and a failure never breaks one. With no email sender configured
(or in tests) nothing is sent.
"""

from datetime import date

from html import escape


def _clock_time(value) -> str:
    hour = value.hour % 12 or 12

    return f"{hour}:{value.minute:02d} {'AM' if value.hour < 12 else 'PM'}"


def describe_session(fitness_class, session_date: date) -> str:
    """"Evening Yoga on Tuesday 1 December 2026 at 6:30 PM"."""

    text = f"{fitness_class.title} on {session_date.strftime('%A')} {session_date.day} {session_date.strftime('%B %Y')}"

    if fitness_class.start_time:
        text += f" at {_clock_time(fitness_class.start_time)}"

    return text


def money(amount_kobo: int, currency: str = "NGN") -> str:
    return f"{currency} {amount_kobo / 100:,.2f}"


class Notifier:

    def __init__(self, email_sender=None, executor=None, app_name: str = "Fitness Booking"):
        self.email_sender = email_sender
        self.executor = executor
        self.app_name = app_name

    # ----------------------------------------------------------- delivery

    def _send(self, to: str, subject: str, lines: list[str]) -> None:
        if self.email_sender is None:
            return

        text = "\n\n".join(lines) + f"\n\n{self.app_name}"
        body = "".join(f"<p>{escape(line)}</p>" for line in lines)
        html = (
            '<div style="font-family:Arial,sans-serif;max-width:480px;margin:auto;'
            'padding:24px;color:#1e1b4b">'
            f'<h2 style="color:#6d28d9;margin:0 0 12px">{escape(self.app_name)}</h2>'
            f"{body}</div>"
        )

        if self.executor is not None:
            self.executor.submit(self.email_sender.send, to, subject, text, html)
        else:
            self.email_sender.send(to, subject, text, html)

    # ------------------------------------------------------------ messages

    def booking_created(self, user, fitness_class, booking) -> None:
        when = describe_session(fitness_class, booking.booking_date)

        if booking.status == "accepted":
            self._send(user.email, f"Booked: {fitness_class.title}", [
                f"Hi {user.name},",
                f"You are booked for {when}.",
                "See you there!"
            ])
        else:
            self._send(user.email, f"Request received: {fitness_class.title}", [
                f"Hi {user.name},",
                f"We received your request for {when}. You will get another email once it is approved."
            ])

    def booking_declined(self, user, fitness_class, booking) -> None:
        self._send(user.email, f"Booking declined: {fitness_class.title}", [
            f"Hi {user.name},",
            f"Sorry, your booking for {describe_session(fitness_class, booking.booking_date)} could not be accepted.",
            "Any class credit you used has been returned to your plan."
        ])

    def booking_cancelled_by_gym(self, user, fitness_class, booking) -> None:
        self._send(user.email, f"Booking cancelled: {fitness_class.title}", [
            f"Hi {user.name},",
            f"Your booking for {describe_session(fitness_class, booking.booking_date)} was cancelled by the gym.",
            "Any class credit you used has been returned to your plan."
        ])

    def session_cancelled(self, user, fitness_class, session_date: date, reason: str | None) -> None:
        lines = [
            f"Hi {user.name},",
            f"We are sorry: {describe_session(fitness_class, session_date)} has been cancelled."
        ]

        if reason:
            lines.append(f"Reason: {reason}")

        lines.append("Your class credit has been returned to your plan.")

        self._send(user.email, f"Class cancelled: {fitness_class.title}", lines)

    def waitlist_promoted(self, user, fitness_class, booking) -> None:
        self._send(user.email, f"A seat opened up: {fitness_class.title}", [
            f"Hi {user.name},",
            f"Good news! A seat opened up and you are now booked for {describe_session(fitness_class, booking.booking_date)}."
        ])

    def reminder(self, user, fitness_class, booking) -> None:
        self._send(user.email, f"Reminder: {fitness_class.title}", [
            f"Hi {user.name},",
            f"A reminder that you are booked for {describe_session(fitness_class, booking.booking_date)}."
        ])

    def payment_receipt(self, user, plan_name: str, amount_kobo: int, end_date: date, currency: str = "NGN") -> None:
        self._send(user.email, f"Receipt: {plan_name}", [
            f"Hi {user.name},",
            f"Thank you! We received {money(amount_kobo, currency)} for {plan_name}.",
            f"Your plan is active until {end_date.strftime('%d %B %Y')}."
        ])
