from datetime import date

from sqlmodel import Session, col, select

from models.membership_model import Membership
from repositories.base_repository import BaseRepository


class MembershipRepository(BaseRepository):

    def __init__(self, session: Session):
        super().__init__(session)

    def save(self, membership: Membership, commit: bool = True) -> Membership:
        self.session.add(membership)
        return self._persist(membership, commit)

    def find_by_id(self, membership_id: int) -> Membership | None:
        return self.session.get(Membership, membership_id)

    def find_by_user(self, user_id: int) -> list[Membership]:
        statement = (
            select(Membership)
            .where(Membership.user_id == user_id)
            .order_by(col(Membership.end_date).desc(), col(Membership.id).desc())
        )

        return list(self.session.exec(statement).all())

    def find_valid_on(self, user_id: int, day: date) -> list[Membership]:
        """Memberships that cover ``day``, the one ending soonest first."""

        statement = (
            select(Membership)
            .where(
                Membership.user_id == user_id,
                Membership.start_date <= day,
                Membership.end_date >= day
            )
            .order_by(col(Membership.end_date), col(Membership.id))
        )

        return list(self.session.exec(statement).all())

    def count_by_plan(self, plan_id: int) -> int:
        statement = select(Membership).where(Membership.plan_id == plan_id)

        return len(self.session.exec(statement).all())
