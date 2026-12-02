import clock
from exceptions import (
    BadRequestError,
    ConflictError,
    NotFoundError,
    PaymentRequiredError,
    PermissionDeniedError
)
from models.enums import UserRole
from models.user_model import User
from models.waitlist_model import WaitlistEntry
from services import credits
from services.schedule import has_ended, runs_on


class WaitlistService:
    """A queue for full classes. When a seat opens, the first person in line
    who can still be booked is booked automatically and emailed."""

    def __init__(
        self,
        waitlist_repository,
        class_repository,
        user_repository,
        booking_repository,
        booking_service
    ):
        self.waitlist_repository = waitlist_repository
        self.class_repository = class_repository
        self.user_repository = user_repository
        self.booking_repository = booking_repository
        self.booking_service = booking_service

    def join(self, actor: User, fitness_class_id: int, session_date) -> tuple[WaitlistEntry, int]:
        if actor.role != UserRole.STUDENT:
            raise PermissionDeniedError("Only students can join a waitlist")

        fitness_class = self.class_repository.find_by_id(fitness_class_id)

        if fitness_class is None:
            raise NotFoundError("Class not found")

        if session_date < clock.today() or has_ended(fitness_class, session_date):
            raise BadRequestError("This session has already ended")

        if not runs_on(fitness_class, session_date):
            raise BadRequestError("This class does not run on that day")

        cancellations = self.booking_service.cancellation_repository

        if cancellations is not None and cancellations.find(fitness_class.id, session_date):
            raise ConflictError("This session has been cancelled")

        taken = self.booking_repository.count_active(fitness_class.id, session_date)

        if taken < fitness_class.capacity:
            raise BadRequestError("There are still seats available: book the class directly")

        if self.booking_repository.exists_active(actor.id, fitness_class.id, session_date):
            raise ConflictError("You already have a booking for this class on that date")

        if self.waitlist_repository.find_user_entry(actor.id, fitness_class.id, session_date):
            raise ConflictError("You are already on the waitlist")

        # No point queueing without a plan when plans are required.
        if (
            self.booking_service.policy.require_membership
            and credits.pick_membership(
                self.booking_service.membership_repository, actor.id, session_date
            ) is None
        ):
            raise PaymentRequiredError(
                "You need an active plan to join the waitlist. Choose a plan first."
            )

        entry = self.waitlist_repository.save(
            WaitlistEntry(
                user_id=actor.id,
                fitness_class_id=fitness_class.id,
                booking_date=session_date,
                created_at=clock.now()
            )
        )

        return entry, self._position(entry)

    def list_mine(self, actor: User) -> list[tuple[WaitlistEntry, int]]:
        today = clock.today()

        return [
            (entry, self._position(entry))
            for entry in self.waitlist_repository.find_by_user(actor.id)
            if entry.booking_date >= today
        ]

    def leave(self, actor: User, entry_id: int) -> None:
        entry = self.waitlist_repository.find_by_id(entry_id)

        if entry is None or entry.user_id != actor.id:
            raise NotFoundError("Waitlist entry not found")

        self.waitlist_repository.delete(entry_id)

    def promote(self, fitness_class_id: int, session_date) -> int:
        """Fill free seats from the queue. Returns how many people got in."""

        fitness_class = self.class_repository.find_by_id(fitness_class_id)

        if fitness_class is None:
            return 0

        promoted = 0

        for entry in self.waitlist_repository.find_for_session(fitness_class_id, session_date):
            if self.booking_repository.count_active(fitness_class_id, session_date) >= fitness_class.capacity:
                break

            student = self.user_repository.find_by_id(entry.user_id)

            if student is None:
                self.waitlist_repository.delete(entry.id)
                continue

            try:
                booking = self.booking_service.create_booking(
                    student, fitness_class_id, session_date, notify=False
                )
            except (PaymentRequiredError, BadRequestError):
                # No plan any more, or the session is over: drop them.
                self.waitlist_repository.delete(entry.id)
                continue
            except ConflictError:
                if self.booking_repository.count_active(fitness_class_id, session_date) >= fitness_class.capacity:
                    break

                # They already have a booking: drop the entry.
                self.waitlist_repository.delete(entry.id)
                continue

            self.waitlist_repository.delete(entry.id)
            self.booking_service.notifier.waitlist_promoted(student, fitness_class, booking)
            promoted += 1

        return promoted

    def _position(self, entry: WaitlistEntry) -> int:
        queue = self.waitlist_repository.find_for_session(
            entry.fitness_class_id, entry.booking_date
        )

        for index, other in enumerate(queue, start=1):
            if other.id == entry.id:
                return index

        return len(queue)
