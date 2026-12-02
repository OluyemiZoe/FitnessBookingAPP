from datetime import date, time

import clock

from exceptions import (
    BadRequestError,
    ConflictError,
    NotFoundError
)
from models.class_cancellation_model import ClassCancellation
from models.class_model import FitnessClass
from models.enums import BookingStatus, UserRole
from models.user_model import User
from services.permissions import ensure_admin
from services import credits
from services.notifier import Notifier
from services.schedule import format_days, has_ended, next_session_date, runs_on


class ClassService:

    def __init__(
        self,
        class_repository,
        user_repository,
        booking_repository,
        cancellation_repository=None,
        waitlist_repository=None,
        membership_repository=None,
        notifier=None
    ):
        self.class_repository = class_repository
        self.user_repository = user_repository
        self.booking_repository = booking_repository
        self.cancellation_repository = cancellation_repository
        self.waitlist_repository = waitlist_repository
        self.membership_repository = membership_repository
        self.notifier = notifier or Notifier()

        # Set after construction: fills seats from the waitlist.
        self.waitlist = None

    def create_class(
        self,
        actor: User,
        title: str,
        capacity: int,
        instructor_id: int | None = None,
        start_time: time | None = None,
        end_time: time | None = None,
        days_of_week: list[int] | None = None
    ) -> FitnessClass:
        ensure_admin(actor)

        title = self._clean_title(title)
        self._validate_capacity(capacity)
        self._validate_instructor(instructor_id)
        self._validate_times(start_time, end_time)
        self._validate_days(days_of_week)

        fitness_class = FitnessClass(
            title=title,
            instructor_id=instructor_id,
            capacity=capacity,
            start_time=start_time,
            end_time=end_time,
            days_of_week=format_days(days_of_week)
        )

        return self.class_repository.save(fitness_class)

    def get_class(self, class_id: int) -> FitnessClass:
        fitness_class = self.class_repository.find_by_id(class_id)

        if fitness_class is None:
            raise NotFoundError("Class not found")

        return fitness_class

    def get_all_classes(self) -> list[FitnessClass]:
        return self.class_repository.find_all()

    def get_classes_by_instructor(
        self,
        instructor_id: int
    ) -> list[FitnessClass]:
        return self.class_repository.find_class_by_instructor(instructor_id)

    def get_availability(self, class_id: int, booking_date: date) -> dict:
        fitness_class = self.get_class(class_id)

        runs = runs_on(fitness_class, booking_date)
        cancelled = self._is_cancelled(class_id, booking_date)

        booked = self.booking_repository.count_active(fitness_class.id, booking_date)

        open_for_booking = runs and not cancelled

        return {
            "fitness_class_id": fitness_class.id,
            "booking_date": booking_date,
            "capacity": fitness_class.capacity,
            "booked": booked,
            "available": max(fitness_class.capacity - booked, 0) if open_for_booking else 0,
            "runs": runs,
            "cancelled": cancelled
        }

    def get_next_availability(self) -> list[dict]:
        """Seats left in each class's next session.

        The next session is the next running day that is not cancelled and
        not over. Seats held by finished sessions are no longer counted, so
        the number goes back up once a session is over. ``session_date`` is
        None when a class has no upcoming session.
        """

        result = []

        for fitness_class in self.class_repository.find_all():
            cancelled = self._cancelled_dates(fitness_class.id)
            session_date = next_session_date(fitness_class, cancelled)

            if session_date is None:
                result.append({
                    "fitness_class_id": fitness_class.id,
                    "session_date": None,
                    "capacity": fitness_class.capacity,
                    "booked": 0,
                    "available": 0
                })
                continue

            booked = self.booking_repository.count_active(
                fitness_class.id,
                session_date
            )

            result.append({
                "fitness_class_id": fitness_class.id,
                "session_date": session_date,
                "capacity": fitness_class.capacity,
                "booked": booked,
                "available": max(fitness_class.capacity - booked, 0)
            })

        return result

    def cancel_session(
        self,
        actor: User,
        class_id: int,
        session_date: date,
        reason: str | None = None
    ) -> ClassCancellation:
        """Cancel one session (holiday, instructor ill...). Everyone booked
        gets their class credit back and an email."""

        ensure_admin(actor)

        fitness_class = self.get_class(class_id)

        if not runs_on(fitness_class, session_date):
            raise BadRequestError("This class does not run on that day")

        if session_date < clock.today() or has_ended(fitness_class, session_date):
            raise BadRequestError("This session is already over")

        if self._is_cancelled(class_id, session_date):
            raise ConflictError("This session is already cancelled")

        affected = []

        for booking in self.booking_repository.find_active_for_session(class_id, session_date):
            credits.refund(self.membership_repository, booking)
            booking.status = BookingStatus.CANCELLED.value
            self.booking_repository.save(booking, commit=False)
            affected.append(booking.student_id)

        if self.waitlist_repository is not None:
            waiting = [
                entry.user_id
                for entry in self.waitlist_repository.find_for_session(class_id, session_date)
            ]
            self.waitlist_repository.delete_for_session(class_id, session_date, commit=False)
            affected.extend(waiting)

        cancellation = self.cancellation_repository.save(
            ClassCancellation(
                fitness_class_id=class_id,
                session_date=session_date,
                reason=(reason or "").strip() or None,
                created_at=clock.now()
            )
        )

        for user_id in dict.fromkeys(affected):
            student = self.user_repository.find_by_id(user_id)

            if student is not None:
                self.notifier.session_cancelled(
                    student, fitness_class, session_date, cancellation.reason
                )

        return cancellation

    def list_cancellations(self, class_id: int) -> list[ClassCancellation]:
        self.get_class(class_id)

        if self.cancellation_repository is None:
            return []

        return self.cancellation_repository.find_upcoming(class_id, clock.today())

    def update_class(
        self,
        actor: User,
        class_id: int,
        title: str,
        instructor_id: int | None,
        capacity: int,
        start_time: time | None = None,
        end_time: time | None = None,
        days_of_week: list[int] | None = None
    ) -> FitnessClass:
        ensure_admin(actor)

        fitness_class = self.get_class(class_id)
        old_capacity = fitness_class.capacity

        title = self._clean_title(title)
        self._validate_capacity(capacity)
        self._validate_instructor(instructor_id)
        self._validate_times(start_time, end_time)
        self._validate_days(days_of_week)

        # Never shrink a class below the seats that are already taken.
        busiest_date = self.booking_repository.max_active_per_date(class_id)

        if capacity < busiest_date:
            raise ConflictError(
                f"Capacity cannot be lower than {busiest_date}, "
                "the number of active bookings on the busiest date"
            )

        fitness_class.title = title
        fitness_class.instructor_id = instructor_id
        fitness_class.capacity = capacity
        fitness_class.start_time = start_time
        fitness_class.end_time = end_time
        fitness_class.days_of_week = format_days(days_of_week)

        saved = self.class_repository.save(fitness_class)

        if capacity > old_capacity:
            self._fill_from_waitlists(saved)

        return saved

    def assign_instructor(
        self,
        actor: User,
        class_id: int,
        instructor_id: int | None
    ) -> FitnessClass:
        """Assign an instructor, or pass None to leave the class unassigned."""

        ensure_admin(actor)

        fitness_class = self.get_class(class_id)

        self._validate_instructor(instructor_id)

        fitness_class.instructor_id = instructor_id

        return self.class_repository.save(fitness_class)

    def delete_class(self, actor: User, class_id: int) -> None:
        ensure_admin(actor)

        self.get_class(class_id)

        if self.booking_repository.count_active_for_class(class_id) > 0:
            raise ConflictError(
                "This class still has active bookings. "
                "Decline or cancel them before deleting the class"
            )

        # Old cancelled / declined bookings go with the class, atomically.
        self.booking_repository.delete_by_class(class_id, commit=False)
        self.class_repository.delete(class_id)

    # ------------------------------------------------------------------
    # Helpers
    # ------------------------------------------------------------------

    def _validate_instructor(self, instructor_id: int | None) -> None:
        if instructor_id is None:
            return

        instructor = self.user_repository.find_by_id(instructor_id)

        if instructor is None:
            raise NotFoundError("Instructor not found")

        if instructor.role != UserRole.INSTRUCTOR:
            raise BadRequestError("The selected user is not an instructor")

    @staticmethod
    def _validate_capacity(capacity: int) -> None:
        if capacity is None or capacity <= 0:
            raise BadRequestError("Capacity must be greater than zero")

    def _cancelled_dates(self, class_id: int) -> set:
        if self.cancellation_repository is None:
            return set()

        return self.cancellation_repository.dates_from(class_id, clock.today())

    def _is_cancelled(self, class_id: int, day: date) -> bool:
        return (
            self.cancellation_repository is not None
            and self.cancellation_repository.find(class_id, day) is not None
        )

    def _fill_from_waitlists(self, fitness_class: FitnessClass) -> None:
        """More seats now: let waiting people in."""

        if self.waitlist is None or self.waitlist_repository is None:
            return

        days = {
            entry.booking_date
            for entry in self.waitlist_repository.find_upcoming_for_class(
                fitness_class.id, clock.today()
            )
        }

        for day in sorted(days):
            self.waitlist.promote(fitness_class.id, day)

    @staticmethod
    def _validate_days(days: list[int] | None) -> None:
        if days and any(day not in range(7) for day in days):
            raise BadRequestError("Days must be numbers from 0 (Monday) to 6 (Sunday)")

    @staticmethod
    def _validate_times(start_time: time | None, end_time: time | None) -> None:
        if start_time is not None and end_time is not None and end_time <= start_time:
            raise BadRequestError("The end time must be after the start time")

    @staticmethod
    def _clean_title(title: str) -> str:
        title = (title or "").strip()

        if not title:
            raise BadRequestError("Title cannot be empty")

        return title
