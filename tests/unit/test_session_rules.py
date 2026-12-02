"""Seats and bookings around the time a session starts and ends."""

from datetime import date, datetime, time, timedelta

import pytest

from exceptions import BadRequestError
from models.enums import BookingStatus, UserRole

TODAY = date.today()
TOMORROW = TODAY + timedelta(days=1)


def at(hour, minute=0):
    return datetime.combine(TODAY, time(hour, minute))


@pytest.fixture
def admin(make_user):
    return make_user(UserRole.ADMIN)


@pytest.fixture
def evening(make_class):
    return make_class("Evening Yoga", capacity=1, start_time=time(17, 0), end_time=time(18, 0))


def test_cannot_book_a_session_that_has_ended(booking_service, make_user, evening, set_now):
    set_now(at(19))

    with pytest.raises(BadRequestError):
        booking_service.create_booking(make_user(), evening.id, TODAY)

    assert booking_service.create_booking(make_user(), evening.id, TOMORROW)


def test_can_still_book_before_the_session_ends(booking_service, make_user, evening, set_now):
    set_now(at(17, 30))

    assert booking_service.create_booking(make_user(), evening.id, TODAY)


def test_cannot_accept_a_booking_whose_session_is_over(
    booking_service, admin, make_user, make_booking, evening, set_now
):
    booking = make_booking(make_user(), evening, TODAY)
    set_now(at(19))

    with pytest.raises(BadRequestError):
        booking_service.accept_booking(admin, booking.id)


def test_finished_sessions_are_closed_out(
    booking_service, admin, make_user, make_booking, evening, set_now
):
    accepted = make_booking(make_user(), evening, TODAY, BookingStatus.ACCEPTED)
    never_approved = make_booking(make_user(), evening, TODAY, BookingStatus.PENDING)
    upcoming = make_booking(make_user(), evening, TOMORROW, BookingStatus.ACCEPTED)

    set_now(at(17, 30))
    assert booking_service.complete_finished() == 0

    set_now(at(19))
    bookings = {b.id: b.status for b in booking_service.list_bookings(admin)}

    assert bookings[accepted.id] == BookingStatus.COMPLETED
    assert bookings[never_approved.id] == BookingStatus.EXPIRED
    assert bookings[upcoming.id] == BookingStatus.ACCEPTED


def test_seats_come_back_when_the_session_is_over(
    class_service, make_user, make_booking, evening, set_now
):
    make_booking(make_user(), evening, TODAY, BookingStatus.ACCEPTED)

    set_now(at(17, 30))
    during = class_service.get_next_availability()[0]

    assert during["session_date"] == TODAY
    assert during["available"] == 0

    set_now(at(19))
    after = class_service.get_next_availability()[0]

    assert after["session_date"] == TOMORROW
    assert after["available"] == 1


def test_pending_and_accepted_bookings_both_hold_a_seat(
    class_service, admin, booking_service, make_user, make_class, set_now
):
    fitness_class = make_class("Spin", capacity=3, end_time=time(23, 0))
    set_now(at(8))

    pending = booking_service.create_booking(make_user(), fitness_class.id, TODAY)
    booking_service.create_booking(make_user(), fitness_class.id, TODAY)

    assert class_service.get_next_availability()[0]["available"] == 1

    booking_service.accept_booking(admin, pending.id)

    assert class_service.get_next_availability()[0]["available"] == 1

    booking_service.cancel_booking(admin, pending.id)

    assert class_service.get_next_availability()[0]["available"] == 2
