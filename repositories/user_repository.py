from sqlmodel import Session, col, func, select

from models.user_model import User
from repositories.base_repository import BaseRepository


class UserRepository(BaseRepository):

    def __init__(self, session: Session):
        super().__init__(session)

    def save(self, user: User, commit: bool = True) -> User:
        self.session.add(user)
        return self._persist(user, commit)

    def find_by_id(self, user_id: int) -> User | None:
        return self.session.get(User, user_id)

    def find_by_email(self, email: str) -> User | None:
        statement = select(User).where(User.email == email)

        return self.session.exec(statement).first()

    def find_by_google_id(self, google_id: str) -> User | None:
        statement = select(User).where(User.google_id == google_id)

        return self.session.exec(statement).first()

    def find_all(self, role: str | None = None) -> list[User]:
        statement = select(User)

        if role is not None:
            statement = statement.where(User.role == role)

        statement = statement.order_by(col(User.id))

        return list(self.session.exec(statement).all())

    def count_by_role(self, role: str) -> int:
        statement = (
            select(func.count())
            .select_from(User)
            .where(User.role == role)
        )

        return self.session.exec(statement).one()

    def delete(self, user_id: int, commit: bool = True) -> bool:
        user = self.session.get(User, user_id)

        if user is None:
            return False

        self.session.delete(user)
        self._persist(None, commit)

        return True
