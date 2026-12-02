from datetime import date

from sqlmodel import Session, col, select

from models.waitlist_model import WaitlistEntry
from repositories.base_repository import BaseRepository


class WaitlistRepository(BaseRepository):

    def __init__(self, session: Session):
        super().__init__(session)

    def save(self, entry: WaitlistEntry, commit: bool = True) -> WaitlistEntry:
        self.session.add(entry)
        return self._persist(entry, commit)

    def find_by_id(self, entry_id: int) -> WaitlistEntry | None:
        return self.session.get(WaitlistEntry, entry_id)

    def find_for_session(
        self,
        fitness_class_id: int,
        booking_date: date
    ) -> list[WaitlistEntry]:
        """The queue for one session, first in line first."""

        statement = (
            select(WaitlistEntry)
            .where(
                WaitlistEntry.fitness_class_id == fitness_class_id,
                WaitlistEntry.booking_date == booking_date
            )
            .order_by(col(WaitlistEntry.id))
        )

        return list(self.session.exec(statement).all())

    def find_by_user(self, user_id: int) -> list[WaitlistEntry]:
        statement = (
            select(WaitlistEntry)
            .where(WaitlistEntry.user_id == user_id)
            .order_by(col(WaitlistEntry.booking_date), col(WaitlistEntry.id))
        )

        return list(self.session.exec(statement).all())

    def find_user_entry(
        self,
        user_id: int,
        fitness_class_id: int,
        booking_date: date
    ) -> WaitlistEntry | None:
        statement = select(WaitlistEntry).where(
            WaitlistEntry.user_id == user_id,
            WaitlistEntry.fitness_class_id == fitness_class_id,
            WaitlistEntry.booking_date == booking_date
        )

        return self.session.exec(statement).first()

    def find_upcoming_for_class(
        self,
        fitness_class_id: int,
        from_date: date
    ) -> list[WaitlistEntry]:
        statement = select(WaitlistEntry).where(
            WaitlistEntry.fitness_class_id == fitness_class_id,
            WaitlistEntry.booking_date >= from_date
        )

        return list(self.session.exec(statement).all())

    def delete(self, entry_id: int, commit: bool = True) -> bool:
        entry = self.session.get(WaitlistEntry, entry_id)

        if entry is None:
            return False

        self.session.delete(entry)
        self._persist(None, commit)

        return True

    def delete_for_session(
        self,
        fitness_class_id: int,
        booking_date: date,
        commit: bool = True
    ) -> None:
        for entry in self.find_for_session(fitness_class_id, booking_date):
            self.session.delete(entry)

        self._persist(None, commit)
