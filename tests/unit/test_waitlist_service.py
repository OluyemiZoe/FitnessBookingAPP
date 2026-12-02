from datetime import date, datetime, time, timedelta

import pytest

from exceptions import (
    BadRequestError,
    ConflictError,
    NotFoundError,
    PaymentRequiredError,
    PermissionDeniedError
)
from models.enums import BookingStatus, UserRole
from services.booking_policy import BookingPolicy

TODAY = date.today()
TOMORROW = TODAY + timedelta(days=1)


@pytest.fixture(autouse=True)
def frozen_clock(set_now):
    set_now(datetime.combine(TODAY, time(10, 0)))


@pytest.fixture
def admin(make_user):
    return make_user(UserRole.ADMIN)


@pytest.fixture
def full_class(make_class, make_user, booking_service):
    """A class with one seat, already taken by someone else."""

    fitness_class = make_class("Yoga", capacity=1, start_time=time(18, 0), end_time=time(19, 0))
    holder = make_user()
    booking = booking_service.create_booking(holder, fitness_class.id, TOMORROW)

    return fitness_class, holder, booking


def test_you_cannot_queue_while_seats_remain(waitlist_service, make_user, make_class):
    roomy = make_class("Roomy", capacity=5)

    with pytest.raises(BadRequestError):
        waitlist_service.join(make_user(), roomy.id, TOMORROW)


def test_people_queue_in_order(waitlist_service, make_user, full_class):
    fitness_class, _, _ = full_class
    first, second = make_user(), make_user()

    _, first_place = waitlist_service.join(first, fitness_class.id, TOMORROW)
    _, second_place = waitlist_service.join(second, fitness_class.id, TOMORROW)

    assert (first_place, second_place) == (1, 2)
    assert [p for _, p in waitlist_service.list_mine(second)] == [2]


def test_joining_rules(waitlist_service, make_user, full_class):
    fitness_class, holder, _ = full_class
    waiting = make_user()
    waitlist_service.join(waiting, fitness_class.id, TOMORROW)

    with pytest.raises(ConflictError):
        waitlist_service.join(waiting, fitness_class.id, TOMORROW)

    with pytest.raises(ConflictError):
        waitlist_service.join(holder, fitness_class.id, TOMORROW)

    with pytest.raises(PermissionDeniedError):
        waitlist_service.join(make_user(UserRole.INSTRUCTOR), fitness_class.id, TOMORROW)

    with pytest.raises(NotFoundError):
        waitlist_service.join(make_user(), 9999, TOMORROW)


def test_you_can_leave_the_queue(waitlist_service, make_user, full_class):
    fitness_class, _, _ = full_class
    waiting, other = make_user(), make_user()
    entry, _ = waitlist_service.join(waiting, fitness_class.id, TOMORROW)

    with pytest.raises(NotFoundError):
        waitlist_service.leave(other, entry.id)

    waitlist_service.leave(waiting, entry.id)

    assert waitlist_service.list_mine(waiting) == []


def test_a_cancelled_seat_goes_to_the_first_in_line(
    booking_service, waitlist_service, booking_repository, notifier, make_user, full_class
):
    fitness_class, holder, booking = full_class
    first, second = make_user(), make_user()
    waitlist_service.join(first, fitness_class.id, TOMORROW)
    waitlist_service.join(second, fitness_class.id, TOMORROW)

    booking_service.cancel_booking(holder, booking.id)

    assert booking_repository.exists_active(first.id, fitness_class.id, TOMORROW)
    assert not booking_repository.exists_active(second.id, fitness_class.id, TOMORROW)
    assert waitlist_service.list_mine(first) == []
    assert [p for _, p in waitlist_service.list_mine(second)] == [1]
    assert "A seat opened up: Yoga" in notifier.subjects(first.email)


def test_the_promoted_person_uses_their_plan(
    booking_service, waitlist_service, membership_repository, make_user, make_membership, full_class
):
    fitness_class, holder, booking = full_class
    waiting = make_user()
    membership = make_membership(waiting, credits_total=2)
    waitlist_service.join(waiting, fitness_class.id, TOMORROW)

    booking_service.cancel_booking(holder, booking.id)

    (promoted,) = [
        b for b in booking_service.list_bookings(waiting)
        if b.fitness_class_id == fitness_class.id
    ]

    assert promoted.status == BookingStatus.ACCEPTED
    assert membership_repository.find_by_id(membership.id).credits_used == 1


def test_people_without_a_plan_are_skipped(
    booking_service, waitlist_service, booking_repository, make_user, make_membership, full_class
):
    fitness_class, holder, booking = full_class
    no_plan, with_plan = make_user(), make_user()
    waitlist_service.join(no_plan, fitness_class.id, TOMORROW)
    waitlist_service.join(with_plan, fitness_class.id, TOMORROW)
    make_membership(with_plan, credits_total=2)

    booking_service.policy = BookingPolicy(require_membership=True, cancel_hours=0)
    booking_service.cancel_booking(holder, booking.id)

    assert not booking_repository.exists_active(no_plan.id, fitness_class.id, TOMORROW)
    assert booking_repository.exists_active(with_plan.id, fitness_class.id, TOMORROW)
    assert waitlist_service.list_mine(no_plan) == []


def test_a_plan_is_needed_to_queue_when_plans_are_required(
    booking_service, waitlist_service, make_user, full_class
):
    fitness_class, _, _ = full_class
    booking_service.policy = BookingPolicy(require_membership=True, cancel_hours=0)

    with pytest.raises(PaymentRequiredError):
        waitlist_service.join(make_user(), fitness_class.id, TOMORROW)


def test_declining_a_booking_also_offers_the_seat(
    booking_service, waitlist_service, booking_repository, admin, make_user, full_class
):
    fitness_class, _, booking = full_class
    waiting = make_user()
    waitlist_service.join(waiting, fitness_class.id, TOMORROW)

    booking_service.decline_booking(admin, booking.id)

    assert booking_repository.exists_active(waiting.id, fitness_class.id, TOMORROW)


def test_more_capacity_lets_waiting_people_in(
    class_service, waitlist_service, booking_repository, admin, make_user, full_class
):
    fitness_class, _, _ = full_class
    first, second = make_user(), make_user()
    waitlist_service.join(first, fitness_class.id, TOMORROW)
    waitlist_service.join(second, fitness_class.id, TOMORROW)

    class_service.update_class(
        admin, fitness_class.id, "Yoga", None, 2, time(18, 0), time(19, 0)
    )

    assert booking_repository.exists_active(first.id, fitness_class.id, TOMORROW)
    assert not booking_repository.exists_active(second.id, fitness_class.id, TOMORROW)
