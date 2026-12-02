from datetime import time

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


def test_admin_can_create_a_class(class_service, admin, make_user):
    instructor = make_user(UserRole.INSTRUCTOR)

    fitness_class = class_service.create_class(
        admin, "  Morning Yoga ", 30, instructor.id
    )

    assert fitness_class.id is not None
    assert fitness_class.title == "Morning Yoga"
    assert fitness_class.capacity == 30
    assert fitness_class.instructor_id == instructor.id


def test_a_class_can_be_created_without_an_instructor(class_service, admin):
    assert class_service.create_class(admin, "Yoga", 5).instructor_id is None


def test_non_admin_cannot_create_a_class(class_service, make_user):
    with pytest.raises(PermissionDeniedError):
        class_service.create_class(make_user(UserRole.STUDENT), "Yoga", 5)


@pytest.mark.parametrize("capacity", [0, -3])
def test_capacity_must_be_positive(class_service, admin, capacity):
    with pytest.raises(BadRequestError):
        class_service.create_class(admin, "Yoga", capacity)


def test_title_cannot_be_blank(class_service, admin):
    with pytest.raises(BadRequestError):
        class_service.create_class(admin, "  ", 5)


def test_instructor_must_exist_and_be_an_instructor(
    class_service, admin, make_user
):
    with pytest.raises(NotFoundError):
        class_service.create_class(admin, "Yoga", 5, instructor_id=9999)

    with pytest.raises(BadRequestError):
        class_service.create_class(
            admin, "Yoga", 5, instructor_id=make_user(UserRole.STUDENT).id
        )


def test_get_class_and_list_classes(class_service, make_class):
    first, second = make_class("Yoga"), make_class("Pilates")

    assert class_service.get_class(first.id).title == "Yoga"
    assert len(class_service.get_all_classes()) == 2

    with pytest.raises(NotFoundError):
        class_service.get_class(9999)


def test_instructor_can_view_assigned_classes(
    class_service, make_user, make_class
):
    coach = make_user(UserRole.INSTRUCTOR)
    other = make_user(UserRole.INSTRUCTOR)
    make_class("Yoga", instructor=coach)
    make_class("Pilates", instructor=coach)
    make_class("Spin", instructor=other)

    classes = class_service.get_classes_by_instructor(coach.id)

    assert [c.title for c in classes] == ["Yoga", "Pilates"]


def test_admin_can_update_a_class(class_service, admin, make_class, make_user):
    instructor = make_user(UserRole.INSTRUCTOR)
    fitness_class = make_class("Morning Yoga", capacity=30)

    updated = class_service.update_class(
        admin, fitness_class.id, "Evening Yoga", instructor.id, 40
    )

    assert updated.title == "Evening Yoga"
    assert updated.instructor_id == instructor.id
    assert updated.capacity == 40


def test_non_admin_cannot_update_a_class(class_service, make_user, make_class):
    with pytest.raises(PermissionDeniedError):
        class_service.update_class(
            make_user(UserRole.STUDENT), make_class().id, "X", None, 5
        )


def test_capacity_cannot_drop_below_existing_bookings_on_one_date(
    class_service, admin, make_user, make_class, make_booking
):
    fitness_class = make_class(capacity=5)
    day = days_from_now(1)
    make_booking(make_user(), fitness_class, day)
    make_booking(make_user(), fitness_class, day)

    with pytest.raises(ConflictError):
        class_service.update_class(admin, fitness_class.id, "Yoga", None, 1)

    assert class_service.update_class(
        admin, fitness_class.id, "Yoga", None, 2
    ).capacity == 2


def test_bookings_on_different_dates_do_not_add_up(
    class_service, admin, make_user, make_class, make_booking
):
    fitness_class = make_class(capacity=5)
    make_booking(make_user(), fitness_class, days_from_now(1))
    make_booking(make_user(), fitness_class, days_from_now(2))

    assert class_service.update_class(
        admin, fitness_class.id, "Yoga", None, 1
    ).capacity == 1


def test_admin_can_assign_and_unassign_an_instructor(
    class_service, admin, make_user, make_class
):
    instructor = make_user(UserRole.INSTRUCTOR)
    fitness_class = make_class()

    assigned = class_service.assign_instructor(
        admin, fitness_class.id, instructor.id
    )
    assert assigned.instructor_id == instructor.id

    unassigned = class_service.assign_instructor(admin, fitness_class.id, None)
    assert unassigned.instructor_id is None


def test_only_admin_can_assign_and_only_to_real_instructors(
    class_service, admin, make_user, make_class
):
    fitness_class = make_class()
    student = make_user(UserRole.STUDENT)

    with pytest.raises(PermissionDeniedError):
        class_service.assign_instructor(student, fitness_class.id, None)

    with pytest.raises(BadRequestError):
        class_service.assign_instructor(admin, fitness_class.id, student.id)

    with pytest.raises(NotFoundError):
        class_service.assign_instructor(admin, 9999, None)


def test_admin_can_delete_a_class(class_service, admin, make_class):
    fitness_class = make_class()

    class_service.delete_class(admin, fitness_class.id)

    with pytest.raises(NotFoundError):
        class_service.get_class(fitness_class.id)


def test_non_admin_cannot_delete_a_class(class_service, make_user, make_class):
    with pytest.raises(PermissionDeniedError):
        class_service.delete_class(make_user(), make_class().id)


def test_class_with_active_bookings_cannot_be_deleted(
    class_service, admin, make_user, make_class, make_booking
):
    fitness_class = make_class()
    make_booking(make_user(), fitness_class)

    with pytest.raises(ConflictError):
        class_service.delete_class(admin, fitness_class.id)


def test_deleting_a_class_removes_its_finished_bookings(
    class_service, admin, booking_repository, make_user, make_class, make_booking
):
    fitness_class = make_class()
    make_booking(make_user(), fitness_class, status=BookingStatus.CANCELLED)
    make_booking(make_user(), fitness_class, status=BookingStatus.DECLINED)

    class_service.delete_class(admin, fitness_class.id)

    assert booking_repository.find_all() == []


def test_availability(class_service, make_user, make_class, make_booking):
    fitness_class = make_class(capacity=3)
    day = days_from_now(1)
    make_booking(make_user(), fitness_class, day)
    make_booking(make_user(), fitness_class, day, BookingStatus.CANCELLED)

    result = class_service.get_availability(fitness_class.id, day)

    assert result["capacity"] == 3
    assert result["booked"] == 1
    assert result["available"] == 2
    assert class_service.get_availability(
        fitness_class.id, days_from_now(2)
    )["available"] == 3


def test_class_can_have_start_and_end_times(class_service, admin):
    fitness_class = class_service.create_class(
        admin, "Evening Yoga", 10, start_time=time(18, 0), end_time=time(19, 0)
    )

    assert fitness_class.start_time == time(18, 0)
    assert fitness_class.end_time == time(19, 0)

    updated = class_service.update_class(
        admin, fitness_class.id, "Evening Yoga", None, 10, time(17, 0), time(18, 30)
    )

    assert updated.start_time == time(17, 0)
    assert updated.end_time == time(18, 30)


def test_end_time_must_be_after_start_time(class_service, admin):
    with pytest.raises(BadRequestError):
        class_service.create_class(
            admin, "Yoga", 10, start_time=time(19, 0), end_time=time(18, 0)
        )
