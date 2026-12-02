from datetime import date

from sqlmodel import Session, col, select

from models.activity_model import ActivityRecord
from repositories.base_repository import BaseRepository


class ActivityRepository(BaseRepository):

    def __init__(self, session: Session):
        super().__init__(session)

    def save(self, record: ActivityRecord, commit: bool = True) -> ActivityRecord:
        self.session.add(record)
        return self._persist(record, commit)

    def find_by_id(self, record_id: int) -> ActivityRecord | None:
        return self.session.get(ActivityRecord, record_id)

    def find_by_user_and_date(
        self,
        user_id: int,
        record_date: date
    ) -> ActivityRecord | None:
        statement = select(ActivityRecord).where(
            ActivityRecord.user_id == user_id,
            ActivityRecord.record_date == record_date
        )

        return self.session.exec(statement).first()

    def find_range(
        self,
        user_id: int,
        start: date | None = None,
        end: date | None = None
    ) -> list[ActivityRecord]:
        statement = select(ActivityRecord).where(ActivityRecord.user_id == user_id)

        if start is not None:
            statement = statement.where(ActivityRecord.record_date >= start)

        if end is not None:
            statement = statement.where(ActivityRecord.record_date <= end)

        statement = statement.order_by(col(ActivityRecord.record_date))

        return list(self.session.exec(statement).all())

    def delete(self, record_id: int, commit: bool = True) -> bool:
        record = self.session.get(ActivityRecord, record_id)

        if record is None:
            return False

        self.session.delete(record)
        self._persist(None, commit)

        return True
