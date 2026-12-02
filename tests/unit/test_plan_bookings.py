"""Booking with plans: credits, the cancellation policy, rescheduling."""

from datetime import date, datetime, time, timedelta

import pytest

from exceptions import (
    BadRequestError,
    ConflictError,
    PaymentRequiredError
)
from models.enums import BookingStatus, UserRole
from services.booking_policy import BookingPolicy

TODAY = date.today()
TOMORROW = TODAY + timedelta(days=1)
IN_TWO_DAYS = TODAY + timedelta(days=2)


def at(day, hour, minute=0):
    return datetime.combine(day, time(hour, minute))


@pytest.fixture(autouse=True)
def frozen_clock(set_now):
    set_now(at(TODAY, 10))


@pytest.fixture
def admin(make_user):
    return make_user(UserRole.ADMIN)


@pytest.fixture
def student(make_user):
    return make_user(UserRole.STUDENT)


@pytest.fixture
def yoga(make_class):
    return make_class("Yoga", capacity=5, start_time=time(18, 0), end_time=time(19, 0))


@pytest.fixture
def plans_required(booking_service):
    booking_service.policy = BookingPolicy(require_membership=True, cancel_hours=2)


def credits_used(membership_repository, membership):
    return membership_repository.find_by_id(membership.id).credits_used


# ------------------------------------------------------------- booking

def test_without_a_plan_the_student_is_asked_to_buy_one(
    booking_service, student, yoga, plans_required
):
    with pytest.raises(PaymentRequiredError):
        booking_service.create_booking(student, yoga.id, TOMORROW)


def test_a_plan_makes_the_booking_instant_and_uses_a_credit(
    booking_service, membership_repository, notifier, student, yoga, make_membership, plans_required
):
    membership = make_membership(student, credits_total=3)

    booking = booking_service.create_booking(student, yoga.id, TOMORROW)

    assert booking.status == BookingStatus.ACCEPTED
    assert booking.membership_id == membership.id
    assert booking.credit_used is True
    assert credits_used(membership_repository, membership) == 1
    assert "Booked: Yoga" in notifier.subjects(student.email)


def test_an_unlimited_plan_spends_no_credit(
    booking_service, membership_repository, student, yoga, make_membership, plans_required
):
    membership = make_membership(student, credits_total=None)

    booking = booking_service.create_booking(student, yoga.id, TOMORROW)

    assert booking.status == BookingStatus.ACCEPTED
    assert not booking.credit_used
    assert credits_used(membership_repository, membership) == 0


def test_a_plan_works_even_when_plans_are_not_required(
    booking_service, student, yoga, make_membership
):
    make_membership(student, credits_total=3)

    assert booking_service.create_booking(student, yoga.id, TOMORROW).status == BookingStatus.ACCEPTED


def test_without_a_plan_and_not_required_the_booking_waits_for_approval(
    booking_service, student, yoga
):
    assert booking_service.create_booking(student, yoga.id, TOMORROW).status == BookingStatus.PENDING


def test_a_used_up_plan_cannot_book_more(
    booking_service, student, yoga, make_membership, plans_required
):
    make_membership(student, credits_total=1)

    booking_service.create_booking(student, yoga.id, TOMORROW)

    with pytest.raises(PaymentRequiredError):
        booking_service.create_booking(student, yoga.id, IN_TWO_DAYS)


def test_a_plan_only_covers_its_own_dates(
    booking_service, student, yoga, make_membership, plans_required
):
    make_membership(student, credits_total=5, end=TODAY)

    with pytest.raises(PaymentRequiredError):
        booking_service.create_booking(student, yoga.id, TOMORROW)


def test_an_admin_can_book_for_a_student_without_a_plan(
    booking_service, admin, student, yoga, plans_required
):
    booking = booking_service.create_booking(admin, yoga.id, TOMORROW, student_id=student.id)

    assert booking.status == BookingStatus.ACCEPTED
    assert booking.membership_id is None


# ---------------------------------------------------------- cancelling

def book(booking_service, student, yoga, make_membership, credits=3):
    membership = make_membership(student, credits_total=credits)

    return membership, booking_service.create_booking(student, yoga.id, TOMORROW)


def test_cancelling_in_time_returns_the_credit(
    booking_service, membership_repository, student, yoga, make_membership, plans_required
):
    membership, booking = book(booking_service, student, yoga, make_membership)

    cancelled = booking_service.cancel_booking(student, booking.id)

    assert cancelled.status == BookingStatus.CANCELLED
    assert not cancelled.credit_used
    assert credits_used(membership_repository, membership) == 0


def test_a_late_cancellation_keeps_the_credit_used(
    booking_service, membership_repository, student, yoga, make_membership, plans_required, set_now
):
    membership, booking = book(booking_service, student, yoga, make_membership)

    set_now(at(TOMORROW, 17))  # less than 2 hours before the 18:00 class

    cancelled = booking_service.cancel_booking(student, booking.id)

    assert cancelled.status == BookingStatus.CANCELLED
    assert credits_used(membership_repository, membership) == 1


def test_an_admin_cancelling_always_returns_the_credit(
    booking_service, membership_repository, notifier, admin, student, yoga,
    make_membership, plans_required, set_now
):
    membership, booking = book(booking_service, student, yoga, make_membership)

    set_now(at(TOMORROW, 17))
    booking_service.cancel_booking(admin, booking.id)

    assert credits_used(membership_repository, membership) == 0
    assert "Booking cancelled: Yoga" in notifier.subjects(student.email)


def test_declining_returns_the_credit(
    booking_service, membership_repository, notifier, admin, student, yoga,
    make_membership, plans_required
):
    membership, booking = book(booking_service, student, yoga, make_membership)

    booking_service.decline_booking(admin, booking.id)

    assert credits_used(membership_repository, membership) == 0
    assert "Booking declined: Yoga" in notifier.subjects(student.email)


def test_a_credit_is_only_ever_returned_once(
    booking_service, membership_repository, student, yoga, make_membership, plans_required
):
    membership, booking = book(booking_service, student, yoga, make_membership)

    booking_service.cancel_booking(student, booking.id)

    with pytest.raises(ConflictError):
        booking_service.cancel_booking(student, booking.id)

    assert credits_used(membership_repository, membership) == 0


def test_deleting_a_booking_returns_the_credit(
    booking_service, membership_repository, admin, student, yoga, make_membership, plans_required
):
    membership, booking = book(booking_service, student, yoga, make_membership)

    booking_service.delete_booking(admin, booking.id)

    assert credits_used(membership_repository, membership) == 0


# ---------------------------------------------------------- rescheduling

def test_moving_a_paid_booking_keeps_it_accepted(
    booking_service, student, yoga, make_membership, plans_required
):
    membership, booking = book(booking_service, student, yoga, make_membership)

    moved = booking_service.update_booking(student, booking.id, booking_date=IN_TWO_DAYS)

    assert moved.booking_date == IN_TWO_DAYS
    assert moved.status == BookingStatus.ACCEPTED
    assert moved.membership_id == membership.id


def test_a_booking_cannot_move_outside_its_plan(
    booking_service, student, yoga, make_membership, plans_required
):
    make_membership(student, credits_total=3, end=TOMORROW)
    booking = booking_service.create_booking(student, yoga.id, TOMORROW)

    with pytest.raises(BadRequestError):
        booking_service.update_booking(student, booking.id, booking_date=IN_TWO_DAYS)


def test_students_cannot_change_a_booking_at_the_last_minute(
    booking_service, admin, student, yoga, make_membership, plans_required, set_now
):
    _, booking = book(booking_service, student, yoga, make_membership)

    set_now(at(TOMORROW, 17))

    with pytest.raises(ConflictError):
        booking_service.update_booking(student, booking.id, booking_date=IN_TWO_DAYS)

    assert booking_service.update_booking(admin, booking.id, booking_date=IN_TWO_DAYS)
