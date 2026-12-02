from sqlmodel import Session, col, select

from models.class_model import FitnessClass
from repositories.base_repository import BaseRepository


class ClassRepository(BaseRepository):

    def __init__(self, session: Session):
        super().__init__(session)

    def save(
        self,
        fitness_class: FitnessClass,
        commit: bool = True
    ) -> FitnessClass:
        self.session.add(fitness_class)
        return self._persist(fitness_class, commit)

    def find_by_id(
        self,
        class_id: int,
        for_update: bool = False
    ) -> FitnessClass | None:
        statement = select(FitnessClass).where(FitnessClass.id == class_id)

        if for_update:
            # Row lock on databases that support it (ignored by SQLite).
            # Used to serialise concurrent bookings of the same class.
            statement = statement.with_for_update()

        return self.session.exec(statement).first()

    def find_all(self) -> list[FitnessClass]:
        statement = select(FitnessClass).order_by(col(FitnessClass.id))

        return list(self.session.exec(statement).all())

    def find_class_by_instructor(
        self,
        instructor_id: int
    ) -> list[FitnessClass]:
        statement = (
            select(FitnessClass)
            .where(FitnessClass.instructor_id == instructor_id)
            .order_by(col(FitnessClass.id))
        )

        return list(self.session.exec(statement).all())

    def unassign_instructor(
        self,
        instructor_id: int,
        commit: bool = True
    ) -> None:
        """Leave every class taught by this instructor without one."""

        for fitness_class in self.find_class_by_instructor(instructor_id):
            fitness_class.instructor_id = None
            self.session.add(fitness_class)

        self._persist(None, commit)

    def delete(self, class_id: int, commit: bool = True) -> bool:
        fitness_class = self.session.get(FitnessClass, class_id)

        if fitness_class is None:
            return False

        self.session.delete(fitness_class)
        self._persist(None, commit)

        return True
