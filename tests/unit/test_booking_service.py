import pytest

from exceptions import (
    BadRequestError,
    ConflictError,
    NotFoundError,
    PermissionDeniedError
)
from models.enums import BookingStatus, UserRole
from tests.helpers import days_from_now


@pytest.fixture
def admin(make_user):
    return make_user(UserRole.ADMIN)


@pytest.fixture
def student(make_user):
    return make_user(UserRole.STUDENT)


@pytest.fixture
def yoga(make_class):
    return make_class("Yoga", capacity=2)


# --------------------------------------------------------------- creating

def test_student_can_book_a_class_and_it_starts_pending(
    booking_service, student, yoga
):
    booking = booking_service.create_booking(student, yoga.id, days_from_now(1))

    assert booking.id is not None
    assert booking.student_id == student.id
    assert booking.fitness_class_id == yoga.id
    assert booking.booking_date == days_from_now(1)
    assert booking.status == BookingStatus.PENDING


def test_a_booking_for_today_is_allowed(booking_service, student, yoga):
    assert booking_service.create_booking(student, yoga.id, days_from_now(0))


def test_booking_in_the_past_is_rejected(booking_service, student, yoga):
    with pytest.raises(BadRequestError):
        booking_service.create_booking(student, yoga.id, days_from_now(-1))


def test_unknown_class_is_rejected(booking_service, student):
    with pytest.raises(NotFoundError):
        booking_service.create_booking(student, 9999, days_from_now(1))


def test_student_cannot_book_for_someone_else(
    booking_service, student, make_user, yoga
):
    other = make_user(UserRole.STUDENT)

    with pytest.raises(PermissionDeniedError):
        booking_service.create_booking(
            student, yoga.id, days_from_now(1), student_id=other.id
        )


def test_instructor_cannot_book(booking_service, make_user, yoga):
    with pytest.raises(PermissionDeniedError):
        booking_service.create_booking(
            make_user(UserRole.INSTRUCTOR), yoga.id, days_from_now(1)
        )


def test_admin_can_book_on_behalf_of_a_student(
    booking_service, admin, student, yoga
):
    booking = booking_service.create_booking(
        admin, yoga.id, days_from_now(1), student_id=student.id
    )

    assert booking.student_id == student.id


def test_admin_booking_needs_a_valid_student(
    booking_service, admin, make_user, yoga
):
    with pytest.raises(BadRequestError):
        booking_service.create_booking(admin, yoga.id, days_from_now(1))

    with pytest.raises(NotFoundError):
        booking_service.create_booking(
            admin, yoga.id, days_from_now(1), student_id=9999
        )

    with pytest.raises(BadRequestError):
        booking_service.create_booking(
            admin, yoga.id, days_from_now(1),
            student_id=make_user(UserRole.INSTRUCTOR).id
        )


def test_duplicate_booking_for_same_class_and_date_is_rejected(
    booking_service, student, yoga
):
    booking_service.create_booking(student, yoga.id, days_from_now(1))

    with pytest.raises(ConflictError):
        booking_service.create_booking(student, yoga.id, days_from_now(1))


def test_same_class_on_another_date_or_another_class_is_allowed(
    booking_service, student, yoga, make_class
):
    booking_service.create_booking(student, yoga.id, days_from_now(1))

    assert booking_service.create_booking(student, yoga.id, days_from_now(2))
    assert booking_service.create_booking(
        student, make_class("Pilates").id, days_from_now(1)
    )


def test_full_class_is_rejected_only_for_that_date(
    booking_service, make_user, yoga
):
    day = days_from_now(1)
    booking_service.create_booking(make_user(), yoga.id, day)
    booking_service.create_booking(make_user(), yoga.id, day)

    with pytest.raises(ConflictError):
        booking_service.create_booking(make_user(), yoga.id, day)

    assert booking_service.create_booking(
        make_user(), yoga.id, days_from_now(2)
    )


def test_declined_and_cancelled_bookings_free_their_seat(
    booking_service, admin, make_user, make_class
):
    fitness_class = make_class(capacity=1)
    day = days_from_now(1)
    first, second = make_user(), make_user()

    booking = booking_service.create_booking(first, fitness_class.id, day)

    with pytest.raises(ConflictError):
        booking_service.create_booking(second, fitness_class.id, day)

    booking_service.decline_booking(admin, booking.id)
    taken = booking_service.create_booking(second, fitness_class.id, day)

    booking_service.cancel_booking(second, taken.id)

    assert booking_service.create_booking(first, fitness_class.id, day)


# --------------------------------------------------------------- changing

def test_student_reschedule_goes_back_to_pending(
    booking_service, admin, student, yoga
):
    booking = booking_service.create_booking(student, yoga.id, days_from_now(1))
    booking_service.accept_booking(admin, booking.id)

    updated = booking_service.update_booking(
        student, booking.id, booking_date=days_from_now(3)
    )

    assert updated.booking_date == days_from_now(3)
    assert updated.status == BookingStatus.PENDING


def test_admin_reschedule_keeps_the_status(booking_service, admin, student, yoga):
    booking = booking_service.create_booking(student, yoga.id, days_from_now(1))
    booking_service.accept_booking(admin, booking.id)

    updated = booking_service.update_booking(
        admin, booking.id, booking_date=days_from_now(3)
    )

    assert updated.status == BookingStatus.ACCEPTED


def test_booking_can_move_to_another_class(
    booking_service, student, yoga, make_class
):
    pilates = make_class("Pilates")
    booking = booking_service.create_booking(student, yoga.id, days_from_now(1))

    updated = booking_service.update_booking(
        student, booking.id, fitness_class_id=pilates.id
    )

    assert updated.fitness_class_id == pilates.id


def test_update_with_no_change_returns_the_booking(
    booking_service, student, yoga
):
    booking = booking_service.create_booking(student, yoga.id, days_from_now(1))

    updated = booking_service.update_booking(
        student, booking.id,
        fitness_class_id=yoga.id, booking_date=days_from_now(1)
    )

    assert updated.id == booking.id
    assert updated.status == BookingStatus.PENDING


def test_update_rules(booking_service, student, make_user, yoga):
    other = make_user(UserRole.STUDENT)
    booking = booking_service.create_booking(student, yoga.id, days_from_now(1))

    with pytest.raises(PermissionDeniedError):
        booking_service.update_booking(
            other, booking.id, booking_date=days_from_now(2)
        )

    with pytest.raises(BadRequestError):
        booking_service.update_booking(
            student, booking.id, booking_date=days_from_now(-2)
        )

    with pytest.raises(NotFoundError):
        booking_service.update_booking(
            student, booking.id, fitness_class_id=9999
        )

    with pytest.raises(NotFoundError):
        booking_service.update_booking(student, 9999, booking_date=days_from_now(2))


def test_update_cannot_move_into_a_full_date_or_a_duplicate(
    booking_service, student, make_user, make_class
):
    fitness_class = make_class(capacity=1)
    busy_day, free_day = days_from_now(2), days_from_now(1)

    booking_service.create_booking(make_user(), fitness_class.id, busy_day)
    booking = booking_service.create_booking(student, fitness_class.id, free_day)

    with pytest.raises(ConflictError):
        booking_service.update_booking(student, booking.id, booking_date=busy_day)


def test_update_cannot_create_a_duplicate_for_the_student(
    booking_service, student, yoga
):
    booking_service.create_booking(student, yoga.id, days_from_now(2))
    booking = booking_service.create_booking(student, yoga.id, days_from_now(1))

    with pytest.raises(ConflictError):
        booking_service.update_booking(
            student, booking.id, booking_date=days_from_now(2)
        )


def test_finished_bookings_cannot_be_changed(booking_service, student, yoga):
    booking = booking_service.create_booking(student, yoga.id, days_from_now(1))
    booking_service.cancel_booking(student, booking.id)

    with pytest.raises(ConflictError):
        booking_service.update_booking(
            student, booking.id, booking_date=days_from_now(2)
        )


# ----------------------------------------------------------------- status

def test_admin_can_accept_a_pending_booking(booking_service, admin, student, yoga):
    booking = booking_service.create_booking(student, yoga.id, days_from_now(1))

    accepted = booking_service.accept_booking(admin, booking.id)

    assert accepted.status == BookingStatus.ACCEPTED


def test_student_cannot_accept_or_decline(booking_service, student, yoga):
    booking = booking_service.create_booking(student, yoga.id, days_from_now(1))

    with pytest.raises(PermissionDeniedError):
        booking_service.accept_booking(student, booking.id)

    with pytest.raises(PermissionDeniedError):
        booking_service.decline_booking(student, booking.id)

    assert booking_service.get_booking(student, booking.id).status == "pending"


def test_only_pending_bookings_can_be_accepted(
    booking_service, admin, student, yoga
):
    booking = booking_service.create_booking(student, yoga.id, days_from_now(1))
    booking_service.accept_booking(admin, booking.id)

    with pytest.raises(ConflictError):
        booking_service.accept_booking(admin, booking.id)

    booking_service.decline_booking(admin, booking.id)

    with pytest.raises(ConflictError):
        booking_service.accept_booking(admin, booking.id)


def test_admin_can_decline_pending_and_accepted_bookings(
    booking_service, admin, make_user, yoga
):
    pending = booking_service.create_booking(make_user(), yoga.id, days_from_now(1))
    accepted = booking_service.create_booking(make_user(), yoga.id, days_from_now(1))
    booking_service.accept_booking(admin, accepted.id)

    assert booking_service.decline_booking(admin, pending.id).status == "declined"
    assert booking_service.decline_booking(admin, accepted.id).status == "declined"

    with pytest.raises(ConflictError):
        booking_service.decline_booking(admin, pending.id)


def test_status_changes_on_missing_bookings_are_not_found(booking_service, admin):
    with pytest.raises(NotFoundError):
        booking_service.accept_booking(admin, 9999)

    with pytest.raises(NotFoundError):
        booking_service.decline_booking(admin, 9999)

    with pytest.raises(NotFoundError):
        booking_service.cancel_booking(admin, 9999)


def test_student_can_cancel_their_booking_and_the_record_is_kept(
    booking_service, student, yoga
):
    booking = booking_service.create_booking(student, yoga.id, days_from_now(1))

    cancelled = booking_service.cancel_booking(student, booking.id)

    assert cancelled.status == BookingStatus.CANCELLED
    assert booking_service.get_booking(student, booking.id) is not None


def test_cancel_rules(booking_service, admin, student, make_user, yoga):
    booking = booking_service.create_booking(student, yoga.id, days_from_now(1))

    with pytest.raises(PermissionDeniedError):
        booking_service.cancel_booking(make_user(UserRole.STUDENT), booking.id)

    booking_service.cancel_booking(admin, booking.id)

    with pytest.raises(ConflictError):
        booking_service.cancel_booking(student, booking.id)


def test_only_admin_can_delete_a_booking(booking_service, admin, student, yoga):
    booking = booking_service.create_booking(student, yoga.id, days_from_now(1))

    with pytest.raises(PermissionDeniedError):
        booking_service.delete_booking(student, booking.id)

    booking_service.delete_booking(admin, booking.id)

    with pytest.raises(NotFoundError):
        booking_service.get_booking(admin, booking.id)

    with pytest.raises(NotFoundError):
        booking_service.delete_booking(admin, booking.id)


# ---------------------------------------------------------------- reading

def test_who_can_view_a_booking(
    booking_service, admin, student, make_user, make_class
):
    coach = make_user(UserRole.INSTRUCTOR)
    fitness_class = make_class(instructor=coach)
    booking = booking_service.create_booking(
        student, fitness_class.id, days_from_now(1)
    )

    assert booking_service.get_booking(student, booking.id)
    assert booking_service.get_booking(admin, booking.id)
    assert booking_service.get_booking(coach, booking.id)

    with pytest.raises(PermissionDeniedError):
        booking_service.get_booking(make_user(UserRole.STUDENT), booking.id)

    with pytest.raises(PermissionDeniedError):
        booking_service.get_booking(make_user(UserRole.INSTRUCTOR), booking.id)

    with pytest.raises(NotFoundError):
        booking_service.get_booking(admin, 9999)


def test_each_role_sees_the_right_bookings(
    booking_service, admin, make_user, make_class
):
    coach = make_user(UserRole.INSTRUCTOR)
    first, second = make_user(), make_user()
    taught = make_class("Taught", instructor=coach)
    other = make_class("Other")

    booking_service.create_booking(first, taught.id, days_from_now(1))
    booking_service.create_booking(second, taught.id, days_from_now(1))
    booking_service.create_booking(first, other.id, days_from_now(1))

    assert len(booking_service.list_bookings(admin)) == 3
    assert len(booking_service.list_bookings(first)) == 2
    assert len(booking_service.list_bookings(second)) == 1
    assert len(booking_service.list_bookings(coach)) == 2
    assert booking_service.list_bookings(make_user(UserRole.INSTRUCTOR)) == []


def test_bookings_can_be_filtered(booking_service, admin, make_user, make_class):
    first, second = make_user(), make_user()
    yoga, pilates = make_class("Yoga"), make_class("Pilates")

    kept = booking_service.create_booking(first, yoga.id, days_from_now(1))
    booking_service.create_booking(second, pilates.id, days_from_now(2))
    booking_service.accept_booking(admin, kept.id)

    assert len(booking_service.list_bookings(admin, status="accepted")) == 1
    assert len(booking_service.list_bookings(admin, fitness_class_id=pilates.id)) == 1
    assert len(
        booking_service.list_bookings(admin, booking_date=days_from_now(2))
    ) == 1

    with pytest.raises(BadRequestError):
        booking_service.list_bookings(admin, status="nonsense")


def test_instructor_filter_cannot_reach_other_classes(
    booking_service, make_user, make_class
):
    coach = make_user(UserRole.INSTRUCTOR)
    make_class("Taught", instructor=coach)
    foreign = make_class("Foreign")
    booking_service.create_booking(make_user(), foreign.id, days_from_now(1))

    assert booking_service.list_bookings(coach, fitness_class_id=foreign.id) == []
