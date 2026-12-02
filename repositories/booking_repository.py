from collections import Counter
from datetime import date

from sqlmodel import Session, col, func, select

from models.booking_model import Booking
from models.enums import ACTIVE_BOOKING_STATUSES
from repositories.base_repository import BaseRepository

_ACTIVE_STATUS_VALUES = [status.value for status in ACTIVE_BOOKING_STATUSES]


class BookingRepository(BaseRepository):

    def __init__(self, session: Session):
        super().__init__(session)

    def save(self, booking: Booking, commit: bool = True) -> Booking:
        self.session.add(booking)
        return self._persist(booking, commit)

    def find_by_id(self, booking_id: int) -> Booking | None:
        return self.session.get(Booking, booking_id)

    def find_filtered(
        self,
        student_id: int | None = None,
        fitness_class_ids: list[int] | None = None,
        status: str | None = None,
        booking_date: date | None = None
    ) -> list[Booking]:
        statement = select(Booking)

        if student_id is not None:
            statement = statement.where(Booking.student_id == student_id)

        if fitness_class_ids is not None:
            statement = statement.where(
                col(Booking.fitness_class_id).in_(fitness_class_ids)
            )

        if status is not None:
            statement = statement.where(Booking.status == status)

        if booking_date is not None:
            statement = statement.where(Booking.booking_date == booking_date)

        statement = statement.order_by(
            col(Booking.booking_date),
            col(Booking.id)
        )

        return list(self.session.exec(statement).all())

    def find_open_until(self, until: date) -> list[Booking]:
        """Pending / accepted bookings dated on or before ``until``."""

        statement = select(Booking).where(
            col(Booking.status).in_(_ACTIVE_STATUS_VALUES),
            Booking.booking_date <= until
        )

        return list(self.session.exec(statement).all())

    def find_active_for_session(
        self,
        fitness_class_id: int,
        booking_date: date
    ) -> list[Booking]:
        statement = select(Booking).where(
            Booking.fitness_class_id == fitness_class_id,
            Booking.booking_date == booking_date,
            col(Booking.status).in_(_ACTIVE_STATUS_VALUES)
        )

        return list(self.session.exec(statement).all())

    def find_reminder_candidates(self, from_date: date, to_date: date) -> list[Booking]:
        """Accepted bookings in a date range that have not been reminded."""

        statement = select(Booking).where(
            Booking.status == "accepted",
            Booking.booking_date >= from_date,
            Booking.booking_date <= to_date,
            col(Booking.reminder_sent_at).is_(None)
        )

        return list(self.session.exec(statement).all())

    def find_all(self) -> list[Booking]:
        return self.find_filtered()

    def count_active(
        self,
        fitness_class_id: int,
        booking_date: date,
        exclude_booking_id: int | None = None
    ) -> int:
        """Seats taken in a class on one date (pending + accepted)."""

        statement = (
            select(func.count())
            .select_from(Booking)
            .where(
                Booking.fitness_class_id == fitness_class_id,
                Booking.booking_date == booking_date,
                col(Booking.status).in_(_ACTIVE_STATUS_VALUES)
            )
        )

        if exclude_booking_id is not None:
            statement = statement.where(Booking.id != exclude_booking_id)

        return self.session.exec(statement).one()

    def exists_active(
        self,
        student_id: int,
        fitness_class_id: int,
        booking_date: date,
        exclude_booking_id: int | None = None
    ) -> bool:
        """Does this student already hold a seat in that class and date?"""

        statement = (
            select(func.count())
            .select_from(Booking)
            .where(
                Booking.student_id == student_id,
                Booking.fitness_class_id == fitness_class_id,
                Booking.booking_date == booking_date,
                col(Booking.status).in_(_ACTIVE_STATUS_VALUES)
            )
        )

        if exclude_booking_id is not None:
            statement = statement.where(Booking.id != exclude_booking_id)

        return self.session.exec(statement).one() > 0

    def count_active_for_class(self, fitness_class_id: int) -> int:
        statement = (
            select(func.count())
            .select_from(Booking)
            .where(
                Booking.fitness_class_id == fitness_class_id,
                col(Booking.status).in_(_ACTIVE_STATUS_VALUES)
            )
        )

        return self.session.exec(statement).one()

    def max_active_per_date(self, fitness_class_id: int) -> int:
        """The busiest date of a class, used before lowering its capacity."""

        statement = select(Booking.booking_date).where(
            Booking.fitness_class_id == fitness_class_id,
            col(Booking.status).in_(_ACTIVE_STATUS_VALUES)
        )

        dates = self.session.exec(statement).all()

        return max(Counter(dates).values(), default=0)

    def delete(self, booking_id: int, commit: bool = True) -> bool:
        booking = self.session.get(Booking, booking_id)

        if booking is None:
            return False

        self.session.delete(booking)
        self._persist(None, commit)

        return True

    def delete_by_student(self, student_id: int, commit: bool = True) -> None:
        self._delete_where(Booking.student_id == student_id, commit)

    def delete_by_class(
        self,
        fitness_class_id: int,
        commit: bool = True
    ) -> None:
        self._delete_where(Booking.fitness_class_id == fitness_class_id, commit)

    def _delete_where(self, condition, commit: bool) -> None:
        bookings = self.session.exec(select(Booking).where(condition)).all()

        for booking in bookings:
            self.session.delete(booking)

        self._persist(None, commit)
