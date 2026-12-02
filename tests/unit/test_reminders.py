from datetime import date, datetime, time, timedelta

import pytest

from models.enums import BookingStatus

TODAY = date.today()
TOMORROW = TODAY + timedelta(days=1)


def at(day, hour, minute=0):
    return datetime.combine(day, time(hour, minute))


@pytest.fixture
def evening(make_class):
    return make_class("Yoga", start_time=time(18, 0), end_time=time(19, 0))


def test_a_reminder_is_sent_once_when_the_class_is_near(
    reminder_service, notifier, make_user, make_booking, evening, set_now
):
    student = make_user()
    make_booking(student, evening, TOMORROW, BookingStatus.ACCEPTED)

    set_now(at(TODAY, 17, 30))  # more than 24 hours before 18:00 tomorrow
    assert reminder_service.send_due() == 0

    set_now(at(TODAY, 19, 0))   # inside the 24-hour window
    assert reminder_service.send_due() == 1
    assert reminder_service.send_due() == 0
    assert notifier.subjects(student.email) == ["Reminder: Yoga"]


def test_only_accepted_bookings_are_reminded(
    reminder_service, make_user, make_booking, evening, set_now
):
    make_booking(make_user(), evening, TOMORROW, BookingStatus.PENDING)
    make_booking(make_user(), evening, TOMORROW, BookingStatus.CANCELLED)

    set_now(at(TODAY, 19, 0))

    assert reminder_service.send_due() == 0


def test_classes_without_a_start_time_are_skipped(
    reminder_service, make_user, make_booking, make_class, set_now
):
    untimed = make_class("Open gym")
    make_booking(make_user(), untimed, TOMORROW, BookingStatus.ACCEPTED)

    set_now(at(TODAY, 19, 0))

    assert reminder_service.send_due() == 0
