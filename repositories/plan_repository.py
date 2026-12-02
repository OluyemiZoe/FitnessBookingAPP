from sqlmodel import Session, col, select

from models.plan_model import Plan
from repositories.base_repository import BaseRepository


class PlanRepository(BaseRepository):

    def __init__(self, session: Session):
        super().__init__(session)

    def save(self, plan: Plan, commit: bool = True) -> Plan:
        self.session.add(plan)
        return self._persist(plan, commit)

    def find_by_id(self, plan_id: int) -> Plan | None:
        return self.session.get(Plan, plan_id)

    def find_all(self, active_only: bool = False) -> list[Plan]:
        statement = select(Plan)

        if active_only:
            statement = statement.where(Plan.is_active == True)  # noqa: E712

        statement = statement.order_by(col(Plan.price_kobo), col(Plan.id))

        return list(self.session.exec(statement).all())

    def delete(self, plan_id: int, commit: bool = True) -> bool:
        plan = self.session.get(Plan, plan_id)

        if plan is None:
            return False

        self.session.delete(plan)
        self._persist(None, commit)

        return True
