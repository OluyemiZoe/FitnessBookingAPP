import threading
from datetime import date, timedelta

import clock

from exceptions import (
    BadRequestError,
    PaymentRequiredError,
    ConflictError,
    NotFoundError,
    PermissionDeniedError
)
from models.booking_model import Booking
from models.enums import ACTIVE_BOOKING_STATUSES, BookingStatus, UserRole
from models.user_model import User
from services import credits
from services.booking_policy import BookingPolicy
from services.notifier import Notifier
from services.permissions import ensure_admin, is_admin
from services.schedule import has_ended, runs_on, session_start

# Checking the free seats and inserting the booking must happen as one step,
# otherwise two simultaneous requests could both take the last seat. This
# lock covers a single server process; the row lock taken on the class (see
# ``ClassRepository.find_by_id(for_update=True)``) covers other databases.
_BOOKING_LOCK = threading.Lock()


class BookingService:

    def __init__(
        self,
        booking_repository,
        user_repository,
        class_repository,
        membership_repository=None,
        cancellation_repository=None,
        notifier=None,
        policy=None
    ):
        self.booking_repository = booking_repository
        self.user_repository = user_repository
        self.class_repository = class_repository
        self.membership_repository = membership_repository
        self.cancellation_repository = cancellation_repository
        self.notifier = notifier or Notifier()
        self.policy = policy or BookingPolicy()

        # Set after construction (it needs this service): promotes people from
        # the waitlist when a seat opens.
        self.waitlist = None

    # ------------------------------------------------------------------
    # Creating and changing bookings
    # ------------------------------------------------------------------

    def create_booking(
        self,
        actor: User,
        fitness_class_id: int,
        booking_date: date,
        student_id: int | None = None,
        notify: bool = True
    ) -> Booking:
        """Book a seat in a class on a given date.

        With an active plan the booking is accepted at once and uses one of
        its class credits. Without one: if the gym requires plans, the
        student is asked to buy one; otherwise the booking waits for an admin.
        An admin booking for a student is always accepted.
        """

        student = self._resolve_student(actor, student_id)
        self._ensure_not_in_past(booking_date)

        with _BOOKING_LOCK:
            fitness_class = self._get_class(fitness_class_id, for_update=True)

            self._ensure_session_open(fitness_class, booking_date)
            self._ensure_session_scheduled(fitness_class, booking_date)
            self._ensure_no_duplicate(student.id, fitness_class.id, booking_date)
            self._ensure_seat_available(fitness_class, booking_date)

            membership = credits.pick_membership(
                self.membership_repository,
                student.id,
                booking_date
            )

            if (
                membership is None
                and self.policy.require_membership
                and not is_admin(actor)
            ):
                raise PaymentRequiredError(
                    "You need an active plan to book classes. Choose a plan first."
                )

            booking = Booking(
                student_id=student.id,
                fitness_class_id=fitness_class.id,
                booking_date=booking_date,
                status=BookingStatus.PENDING.value
            )

            if membership is not None:
                booking.status = BookingStatus.ACCEPTED.value
                credits.consume(self.membership_repository, membership, booking)
            elif is_admin(actor):
                booking.status = BookingStatus.ACCEPTED.value

            saved = self.booking_repository.save(booking)

        if notify:
            self.notifier.booking_created(student, fitness_class, saved)

        return saved

    def update_booking(
        self,
        actor: User,
        booking_id: int,
        fitness_class_id: int | None = None,
        booking_date: date | None = None
    ) -> Booking:
        """Move a booking to another class and/or date.

        The same rules as a new booking apply, and a student can only do it
        before the cancellation deadline. A booking paid with a plan keeps its
        status; one without a plan goes back to pending for approval.
        """

        booking = self._get_booking(booking_id)
        self._ensure_owner_or_admin(actor, booking)
        self._ensure_active(booking, "changed")

        new_class_id = (
            booking.fitness_class_id
            if fitness_class_id is None else fitness_class_id
        )
        new_date = booking.booking_date if booking_date is None else booking_date

        if (
            new_class_id == booking.fitness_class_id
            and new_date == booking.booking_date
        ):
            return booking

        self._ensure_not_in_past(new_date)

        old_class = self.class_repository.find_by_id(booking.fitness_class_id)

        if (
            not is_admin(actor)
            and old_class is not None
            and not self._before_deadline(old_class, booking.booking_date)
        ):
            raise ConflictError(
                "It is too late to change this booking: changes close "
                f"{self.policy.cancel_hours} hours before the class."
            )

        old_session = (booking.fitness_class_id, booking.booking_date)

        with _BOOKING_LOCK:
            fitness_class = self._get_class(new_class_id, for_update=True)

            self._ensure_session_open(fitness_class, new_date)
            self._ensure_session_scheduled(fitness_class, new_date)
            self._ensure_no_duplicate(
                booking.student_id,
                fitness_class.id,
                new_date,
                exclude_booking_id=booking.id
            )
            self._ensure_seat_available(
                fitness_class,
                new_date,
                exclude_booking_id=booking.id
            )

            if booking.membership_id is not None:
                membership = self.membership_repository.find_by_id(booking.membership_id)

                if (
                    membership is None
                    or not membership.start_date <= new_date <= membership.end_date
                ):
                    raise BadRequestError("Your plan is not valid on that date")
            elif not is_admin(actor):
                booking.status = BookingStatus.PENDING.value

            booking.fitness_class_id = fitness_class.id
            booking.booking_date = new_date

            saved = self.booking_repository.save(booking)

        # The old seat is free now.
        self._release_seat(*old_session)

        return saved

    # ------------------------------------------------------------------
    # Status changes
    # ------------------------------------------------------------------

    def accept_booking(self, actor: User, booking_id: int) -> Booking:
        ensure_admin(actor)

        booking = self._get_booking(booking_id)

        if booking.status != BookingStatus.PENDING:
            raise ConflictError("Only pending bookings can be accepted")

        fitness_class = self.class_repository.find_by_id(booking.fitness_class_id)

        if fitness_class is not None:
            self._ensure_session_open(fitness_class, booking.booking_date)

        booking.status = BookingStatus.ACCEPTED.value
        saved = self.booking_repository.save(booking)

        self._notify(saved, fitness_class, "booking_created")

        return saved

    def decline_booking(self, actor: User, booking_id: int) -> Booking:
        ensure_admin(actor)

        booking = self._get_booking(booking_id)
        self._ensure_active(booking, "declined")

        credits.refund(self.membership_repository, booking)
        booking.status = BookingStatus.DECLINED.value
        saved = self.booking_repository.save(booking)

        self._release_seat(booking.fitness_class_id, booking.booking_date)
        self._notify(saved, None, "booking_declined")

        return saved

    def cancel_booking(self, actor: User, booking_id: int) -> Booking:
        """Cancel a booking. The record is kept; the seat is freed.

        A student who cancels in time (see the cancellation policy) gets the
        class credit back; a late cancellation keeps it used. An admin
        cancelling always returns it.
        """

        booking = self._get_booking(booking_id)
        self._ensure_owner_or_admin(actor, booking)
        self._ensure_active(booking, "cancelled")

        fitness_class = self.class_repository.find_by_id(booking.fitness_class_id)

        if is_admin(actor) or fitness_class is None or self._before_deadline(
            fitness_class, booking.booking_date
        ):
            credits.refund(self.membership_repository, booking)

        booking.status = BookingStatus.CANCELLED.value
        saved = self.booking_repository.save(booking)

        self._release_seat(booking.fitness_class_id, booking.booking_date)

        if is_admin(actor) and booking.student_id != actor.id:
            self._notify(saved, fitness_class, "booking_cancelled_by_gym")

        return saved

    def delete_booking(self, actor: User, booking_id: int) -> None:
        """Permanently remove a booking record (admin only)."""

        ensure_admin(actor)

        booking = self.booking_repository.find_by_id(booking_id)

        if booking is None:
            raise NotFoundError("Booking not found")

        was_active = booking.status in ACTIVE_BOOKING_STATUSES
        session = (booking.fitness_class_id, booking.booking_date)

        if was_active:
            credits.refund(self.membership_repository, booking)

        self.booking_repository.delete(booking_id)

        if was_active:
            self._release_seat(*session)

    # ------------------------------------------------------------------
    # Reading
    # ------------------------------------------------------------------

    def complete_finished(self) -> int:
        """Close bookings whose session is over.

        Accepted bookings become ``completed`` and never-approved ones
        ``expired``. Their seats are no longer counted. Returns how many
        bookings changed. Runs whenever bookings are read.
        """

        now = clock.now()
        classes = {}
        changed = 0

        for booking in self.booking_repository.find_open_until(now.date()):
            if booking.fitness_class_id not in classes:
                classes[booking.fitness_class_id] = self.class_repository.find_by_id(
                    booking.fitness_class_id
                )

            fitness_class = classes[booking.fitness_class_id]

            if fitness_class is None or not has_ended(
                fitness_class, booking.booking_date
            ):
                continue

            if booking.status == BookingStatus.ACCEPTED:
                booking.status = BookingStatus.COMPLETED.value
            else:
                booking.status = BookingStatus.EXPIRED.value

            self.booking_repository.save(booking, commit=False)
            changed += 1

        if changed:
            self.booking_repository.commit()

        return changed

    def get_booking(self, actor: User, booking_id: int) -> Booking:
        self.complete_finished()

        booking = self._get_booking(booking_id)
        self._ensure_can_view(actor, booking)

        return booking

    def list_bookings(
        self,
        actor: User,
        fitness_class_id: int | None = None,
        status: BookingStatus | str | None = None,
        booking_date: date | None = None
    ) -> list[Booking]:
        """List the bookings the actor is allowed to see.

        Admins see everything, instructors see the bookings of the classes
        they teach, and students see their own bookings.
        """

        self.complete_finished()

        status_value = None

        if status is not None:
            try:
                status_value = BookingStatus(status).value
            except ValueError as error:
                raise BadRequestError("Invalid booking status") from error

        student_id = None
        class_ids = None

        if actor.role == UserRole.STUDENT:
            student_id = actor.id

        elif actor.role == UserRole.INSTRUCTOR:
            class_ids = [
                fitness_class.id
                for fitness_class
                in self.class_repository.find_class_by_instructor(actor.id)
            ]

            if not class_ids:
                return []

        if fitness_class_id is not None:
            if class_ids is not None and fitness_class_id not in class_ids:
                return []

            class_ids = [fitness_class_id]

        return self.booking_repository.find_filtered(
            student_id=student_id,
            fitness_class_ids=class_ids,
            status=status_value,
            booking_date=booking_date
        )

    # ------------------------------------------------------------------
    # Rules and helpers
    # ------------------------------------------------------------------

    def _get_booking(self, booking_id: int) -> Booking:
        booking = self.booking_repository.find_by_id(booking_id)

        if booking is None:
            raise NotFoundError("Booking not found")

        return booking

    def _get_class(self, class_id: int, for_update: bool = False):
        fitness_class = self.class_repository.find_by_id(
            class_id,
            for_update=for_update
        )

        if fitness_class is None:
            raise NotFoundError("Class not found")

        return fitness_class

    def _resolve_student(
        self,
        actor: User,
        student_id: int | None
    ) -> User:
        if actor.role == UserRole.STUDENT:
            if student_id is not None and student_id != actor.id:
                raise PermissionDeniedError(
                    "Students can only book classes for themselves"
                )

            return actor

        if actor.role == UserRole.ADMIN:
            if student_id is None:
                raise BadRequestError(
                    "student_id is required when an admin books a class"
                )

            student = self.user_repository.find_by_id(student_id)

            if student is None:
                raise NotFoundError("Student not found")

            if student.role != UserRole.STUDENT:
                raise BadRequestError("Bookings can only be made for students")

            return student

        raise PermissionDeniedError("Instructors cannot book classes")

    @staticmethod
    def _ensure_not_in_past(booking_date: date) -> None:
        if booking_date < clock.today():
            raise BadRequestError("The booking date cannot be in the past")

    @staticmethod
    def _ensure_session_open(fitness_class, booking_date: date) -> None:
        if has_ended(fitness_class, booking_date):
            raise BadRequestError("This session has already ended")

    def _ensure_session_scheduled(self, fitness_class, booking_date: date) -> None:
        if not runs_on(fitness_class, booking_date):
            raise BadRequestError("This class does not run on that day")

        if (
            self.cancellation_repository is not None
            and self.cancellation_repository.find(fitness_class.id, booking_date)
        ):
            raise ConflictError("This session has been cancelled")

    def _before_deadline(self, fitness_class, booking_date: date) -> bool:
        deadline = session_start(fitness_class, booking_date) - timedelta(
            hours=self.policy.cancel_hours
        )

        return clock.now() <= deadline

    def _release_seat(self, fitness_class_id: int, booking_date: date) -> None:
        """A seat just opened: offer it to the next person on the waitlist."""

        if self.waitlist is not None:
            self.waitlist.promote(fitness_class_id, booking_date)

    def _notify(self, booking: Booking, fitness_class, method: str) -> None:
        student = self.user_repository.find_by_id(booking.student_id)

        if fitness_class is None:
            fitness_class = self.class_repository.find_by_id(booking.fitness_class_id)

        if student is not None and fitness_class is not None:
            getattr(self.notifier, method)(student, fitness_class, booking)

    def _ensure_no_duplicate(
        self,
        student_id: int,
        fitness_class_id: int,
        booking_date: date,
        exclude_booking_id: int | None = None
    ) -> None:
        if self.booking_repository.exists_active(
            student_id,
            fitness_class_id,
            booking_date,
            exclude_booking_id
        ):
            raise ConflictError(
                "The student already has a booking for this class on that date"
            )

    def _ensure_seat_available(
        self,
        fitness_class,
        booking_date: date,
        exclude_booking_id: int | None = None
    ) -> None:
        taken = self.booking_repository.count_active(
            fitness_class.id,
            booking_date,
            exclude_booking_id
        )

        if taken >= fitness_class.capacity:
            raise ConflictError("This class is full on the selected date")

    @staticmethod
    def _ensure_active(booking: Booking, action: str) -> None:
        if booking.status not in ACTIVE_BOOKING_STATUSES:
            raise ConflictError(
                f"A {booking.status} booking cannot be {action}"
            )

    @staticmethod
    def _ensure_owner_or_admin(actor: User, booking: Booking) -> None:
        if not is_admin(actor) and booking.student_id != actor.id:
            raise PermissionDeniedError(
                "You can only manage your own bookings"
            )

    def _ensure_can_view(self, actor: User, booking: Booking) -> None:
        if is_admin(actor) or booking.student_id == actor.id:
            return

        if actor.role == UserRole.INSTRUCTOR:
            fitness_class = self.class_repository.find_by_id(
                booking.fitness_class_id
            )

            if (
                fitness_class is not None
                and fitness_class.instructor_id == actor.id
            ):
                return

        raise PermissionDeniedError("You do not have access to this booking")
