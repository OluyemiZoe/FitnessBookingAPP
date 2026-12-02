from sqlalchemy.exc import SQLAlchemyError
from sqlmodel import Session


class BaseRepository:
    """Shared plumbing for the repositories.

    Every repository works on a ``Session`` that is handed to it, so several
    repositories used together in one request share one transaction.
    """

    def __init__(self, session: Session):
        self.session = session

    def _persist(self, entity, commit: bool = True):
        """Write ``entity`` to the database.

        With ``commit=False`` the change is only flushed, which lets a
        service combine several repository calls into one atomic commit.
        """

        try:
            if commit:
                self.session.commit()
            else:
                self.session.flush()
        except SQLAlchemyError:
            self.session.rollback()
            raise

        if entity is not None:
            self.session.refresh(entity)

        return entity

    def commit(self) -> None:
        try:
            self.session.commit()
        except SQLAlchemyError:
            self.session.rollback()
            raise
