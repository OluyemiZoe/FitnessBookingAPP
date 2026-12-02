from datetime import date

from sqlmodel import Session, col, select

from models.class_cancellation_model import ClassCancellation
from repositories.base_repository import BaseRepository


class ClassCancellationRepository(BaseRepository):

    def __init__(self, session: Session):
        super().__init__(session)

    def save(
        self,
        cancellation: ClassCancellation,
        commit: bool = True
    ) -> ClassCancellation:
        self.session.add(cancellation)
        return self._persist(cancellation, commit)

    def find(
        self,
        fitness_class_id: int,
        session_date: date
    ) -> ClassCancellation | None:
        statement = select(ClassCancellation).where(
            ClassCancellation.fitness_class_id == fitness_class_id,
            ClassCancellation.session_date == session_date
        )

        return self.session.exec(statement).first()

    def dates_from(self, fitness_class_id: int, from_date: date) -> set[date]:
        statement = select(ClassCancellation.session_date).where(
            ClassCancellation.fitness_class_id == fitness_class_id,
            ClassCancellation.session_date >= from_date
        )

        return set(self.session.exec(statement).all())

    def find_upcoming(
        self,
        fitness_class_id: int,
        from_date: date
    ) -> list[ClassCancellation]:
        statement = (
            select(ClassCancellation)
            .where(
                ClassCancellation.fitness_class_id == fitness_class_id,
                ClassCancellation.session_date >= from_date
            )
            .order_by(col(ClassCancellation.session_date))
        )

        return list(self.session.exec(statement).all())
