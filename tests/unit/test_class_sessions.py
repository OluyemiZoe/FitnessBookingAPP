"""Weekly schedules and cancelled sessions."""

from datetime import date, datetime, time, timedelta

import pytest

from exceptions import (
    BadRequestError,
    ConflictError,
    PermissionDeniedError
)
from models.enums import BookingStatus, UserRole
from services.schedule import format_days, next_session_date, parse_days, runs_on

# 1 January 2030 is a Tuesday.
TUESDAY = date(2030, 1, 1)
NEXT_MONDAY = date(2030, 1, 7)


@pytest.fixture
def admin(make_user):
    return make_user(UserRole.ADMIN)


def test_days_are_stored_as_text_and_read_back():
    assert format_days([4, 0, 2, 2]) == "0,2,4"
    assert format_days([]) is None
    assert parse_days("0,2,4") == [0, 2, 4]
    assert parse_days(None) == []


def test_admin_sets_and_clears_the_days(class_service, admin):
    fitness_class = class_service.create_class(admin, "Yoga", 10, days_of_week=[0, 2, 4])

    assert fitness_class.days_of_week == "0,2,4"

    cleared = class_service.update_class(admin, fitness_class.id, "Yoga", None, 10)

    assert cleared.days_of_week is None


def test_invalid_days_are_rejected(class_service, admin):
    with pytest.raises(BadRequestError):
        class_service.create_class(admin, "Yoga", 10, days_of_week=[0, 7])


def test_runs_on_follows_the_weekdays(make_class):
    mondays = make_class("Mondays", days_of_week="0")
    every_day = make_class("Daily")

    assert runs_on(mondays, NEXT_MONDAY)
    assert not runs_on(mondays, TUESDAY)
    assert runs_on(every_day, TUESDAY)


def test_a_class_cannot_be_booked_on_a_day_it_does_not_run(
    booking_service, make_user, make_class, set_now
):
    set_now(datetime.combine(TUESDAY, time(10, 0)))
    mondays = make_class("Mondays", days_of_week="0")
    student = make_user()

    with pytest.raises(BadRequestError):
        booking_service.create_booking(student, mondays.id, TUESDAY)

    assert booking_service.create_booking(student, mondays.id, NEXT_MONDAY)


def test_the_next_session_skips_days_the_class_does_not_run(make_class, set_now):
    set_now(datetime.combine(TUESDAY, time(10, 0)))
    mondays = make_class("Mondays", days_of_week="0")

    assert next_session_date(mondays) == NEXT_MONDAY


def test_the_next_session_skips_cancelled_days(make_class, set_now):
    set_now(datetime.combine(TUESDAY, time(10, 0)))
    mondays = make_class("Mondays", days_of_week="0")

    assert next_session_date(mondays, {NEXT_MONDAY}) == NEXT_MONDAY + timedelta(days=7)


def test_next_availability_points_at_the_next_running_day(class_service, make_class, set_now):
    set_now(datetime.combine(TUESDAY, time(10, 0)))
    make_class("Mondays", days_of_week="0")

    assert class_service.get_next_availability()[0]["session_date"] == NEXT_MONDAY


# ------------------------------------------------------ cancelling a session

@pytest.fixture
def booked_session(booking_service, make_user, make_class, make_membership, set_now):
    set_now(datetime.combine(TUESDAY, time(10, 0)))

    fitness_class = make_class("Yoga", capacity=3, start_time=time(18, 0), end_time=time(19, 0))
    with_plan, without_plan = make_user(), make_user()
    membership = make_membership(
        with_plan, credits_total=3, start=TUESDAY, end=TUESDAY + timedelta(days=29)
    )

    paid = booking_service.create_booking(with_plan, fitness_class.id, NEXT_MONDAY)
    pending = booking_service.create_booking(without_plan, fitness_class.id, NEXT_MONDAY)

    return fitness_class, with_plan, without_plan, membership, paid, pending


def test_cancelling_a_session_cancels_every_booking_and_refunds(
    class_service, booking_repository, membership_repository, notifier, admin, booked_session
):
    fitness_class, with_plan, without_plan, membership, paid, pending = booked_session

    cancellation = class_service.cancel_session(admin, fitness_class.id, NEXT_MONDAY, "Public holiday")

    assert cancellation.reason == "Public holiday"
    assert booking_repository.find_by_id(paid.id).status == BookingStatus.CANCELLED
    assert booking_repository.find_by_id(pending.id).status == BookingStatus.CANCELLED
    assert membership_repository.find_by_id(membership.id).credits_used == 0
    assert "Class cancelled: Yoga" in notifier.subjects(with_plan.email)
    assert "Class cancelled: Yoga" in notifier.subjects(without_plan.email)


def test_a_cancelled_session_cannot_be_booked_or_cancelled_again(
    class_service, booking_service, admin, make_user, booked_session
):
    fitness_class, *_ = booked_session
    class_service.cancel_session(admin, fitness_class.id, NEXT_MONDAY)

    with pytest.raises(ConflictError):
        booking_service.create_booking(make_user(), fitness_class.id, NEXT_MONDAY)

    with pytest.raises(ConflictError):
        class_service.cancel_session(admin, fitness_class.id, NEXT_MONDAY)

    availability = class_service.get_availability(fitness_class.id, NEXT_MONDAY)

    assert availability["cancelled"] is True
    assert availability["available"] == 0


def test_other_days_are_not_affected(class_service, booking_service, admin, make_user, booked_session):
    fitness_class, *_ = booked_session
    class_service.cancel_session(admin, fitness_class.id, NEXT_MONDAY)

    assert booking_service.create_booking(
        make_user(), fitness_class.id, NEXT_MONDAY + timedelta(days=1)
    )


def test_cancelling_a_session_clears_its_waitlist(
    class_service, waitlist_service, make_user, make_class, booking_service, admin, set_now
):
    set_now(datetime.combine(TUESDAY, time(10, 0)))
    full = make_class("Full", capacity=1)
    booking_service.create_booking(make_user(), full.id, NEXT_MONDAY)
    waiting = make_user()
    waitlist_service.join(waiting, full.id, NEXT_MONDAY)

    class_service.cancel_session(admin, full.id, NEXT_MONDAY)

    assert waitlist_service.list_mine(waiting) == []


def test_session_cancellation_rules(class_service, admin, make_user, make_class, set_now):
    set_now(datetime.combine(TUESDAY, time(10, 0)))
    mondays = make_class("Mondays", days_of_week="0")

    with pytest.raises(PermissionDeniedError):
        class_service.cancel_session(make_user(), mondays.id, NEXT_MONDAY)

    with pytest.raises(BadRequestError):
        class_service.cancel_session(admin, mondays.id, TUESDAY + timedelta(days=2))  # a Thursday

    with pytest.raises(BadRequestError):
        class_service.cancel_session(admin, mondays.id, TUESDAY - timedelta(days=1))  # past


def test_upcoming_cancellations_can_be_listed(class_service, admin, make_class, set_now):
    set_now(datetime.combine(TUESDAY, time(10, 0)))
    daily = make_class("Daily")
    class_service.cancel_session(admin, daily.id, TUESDAY + timedelta(days=3), "Maintenance")

    assert [c.reason for c in class_service.list_cancellations(daily.id)] == ["Maintenance"]
