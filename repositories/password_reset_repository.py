from datetime import datetime

from sqlmodel import Session, col, select

from models.password_reset_model import PasswordReset
from repositories.base_repository import BaseRepository


class PasswordResetRepository(BaseRepository):

    def __init__(self, session: Session):
        super().__init__(session)

    def save(self, reset: PasswordReset, commit: bool = True) -> PasswordReset:
        self.session.add(reset)
        return self._persist(reset, commit)

    def find_by_user(self, user_id: int) -> list[PasswordReset]:
        statement = (
            select(PasswordReset)
            .where(PasswordReset.user_id == user_id)
            .order_by(col(PasswordReset.id))
        )

        return list(self.session.exec(statement).all())

    def find_latest_for_user(self, user_id: int) -> PasswordReset | None:
        statement = (
            select(PasswordReset)
            .where(PasswordReset.user_id == user_id)
            .order_by(col(PasswordReset.id).desc())
        )

        return self.session.exec(statement).first()

    def delete_by_user(self, user_id: int, commit: bool = True) -> None:
        for reset in self.find_by_user(user_id):
            self.session.delete(reset)

        self._persist(None, commit)

    def delete_older_than(self, cutoff: datetime, commit: bool = True) -> None:
        statement = select(PasswordReset).where(PasswordReset.created_at < cutoff)

        for reset in self.session.exec(statement).all():
            self.session.delete(reset)

        self._persist(None, commit)
