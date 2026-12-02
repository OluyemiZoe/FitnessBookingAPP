from models.enums import BookingStatus
from tests.helpers import days_from_now


def test_to_save_and_find_booking(booking_repository, make_user, make_class, make_booking):
    booking = make_booking(make_user(), make_class())

    found = booking_repository.find_by_id(booking.id)

    assert found.status == BookingStatus.PENDING
    assert found.booking_date == days_from_now(1)


def test_find_filtered(booking_repository, make_user, make_class, make_booking):
    first, second = make_user(), make_user()
    yoga, pilates = make_class("Yoga"), make_class("Pilates")

    make_booking(first, yoga, days_from_now(1))
    make_booking(first, pilates, days_from_now(2), BookingStatus.ACCEPTED)
    make_booking(second, yoga, days_from_now(2))

    assert len(booking_repository.find_all()) == 3
    assert len(booking_repository.find_filtered(student_id=first.id)) == 2
    assert len(
        booking_repository.find_filtered(fitness_class_ids=[yoga.id])
    ) == 2
    assert len(booking_repository.find_filtered(status="accepted")) == 1
    assert len(
        booking_repository.find_filtered(booking_date=days_from_now(2))
    ) == 2
    assert booking_repository.find_filtered(fitness_class_ids=[]) == []


def test_count_active_ignores_declined_cancelled_and_other_dates(
    booking_repository, make_user, make_class, make_booking
):
    fitness_class = make_class()
    day = days_from_now(1)

    make_booking(make_user(), fitness_class, day, BookingStatus.PENDING)
    make_booking(make_user(), fitness_class, day, BookingStatus.ACCEPTED)
    make_booking(make_user(), fitness_class, day, BookingStatus.DECLINED)
    make_booking(make_user(), fitness_class, day, BookingStatus.CANCELLED)
    make_booking(make_user(), fitness_class, days_from_now(2))

    assert booking_repository.count_active(fitness_class.id, day) == 2


def test_count_active_can_exclude_one_booking(
    booking_repository, make_user, make_class, make_booking
):
    fitness_class = make_class()
    booking = make_booking(make_user(), fitness_class)

    count = booking_repository.count_active(
        fitness_class.id,
        booking.booking_date,
        exclude_booking_id=booking.id
    )

    assert count == 0


def test_exists_active(booking_repository, make_user, make_class, make_booking):
    student = make_user()
    fitness_class = make_class()
    day = days_from_now(1)

    make_booking(student, fitness_class, day, BookingStatus.CANCELLED)

    assert not booking_repository.exists_active(student.id, fitness_class.id, day)

    make_booking(student, fitness_class, day)

    assert booking_repository.exists_active(student.id, fitness_class.id, day)
    assert not booking_repository.exists_active(
        student.id, fitness_class.id, days_from_now(2)
    )


def test_max_active_per_date(booking_repository, make_user, make_class, make_booking):
    fitness_class = make_class()

    make_booking(make_user(), fitness_class, days_from_now(1))
    make_booking(make_user(), fitness_class, days_from_now(1))
    make_booking(make_user(), fitness_class, days_from_now(2))
    make_booking(make_user(), fitness_class, days_from_now(2), BookingStatus.DECLINED)

    assert booking_repository.max_active_per_date(fitness_class.id) == 2
    assert booking_repository.count_active_for_class(fitness_class.id) == 3


def test_delete_booking(booking_repository, make_user, make_class, make_booking):
    booking = make_booking(make_user(), make_class())

    assert booking_repository.delete(booking.id) is True
    assert booking_repository.find_by_id(booking.id) is None
    assert booking_repository.delete(booking.id) is False


def test_delete_by_student_and_by_class(
    booking_repository, make_user, make_class, make_booking
):
    first, second = make_user(), make_user()
    yoga, pilates = make_class("Yoga"), make_class("Pilates")

    make_booking(first, yoga)
    make_booking(first, pilates)
    make_booking(second, yoga)

    booking_repository.delete_by_student(first.id)
    assert len(booking_repository.find_all()) == 1

    booking_repository.delete_by_class(yoga.id)
    assert booking_repository.find_all() == []
