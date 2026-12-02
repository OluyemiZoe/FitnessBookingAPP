from sqlmodel import Session, col, select

from models.payment_model import Payment
from repositories.base_repository import BaseRepository


class PaymentRepository(BaseRepository):

    def __init__(self, session: Session):
        super().__init__(session)

    def save(self, payment: Payment, commit: bool = True) -> Payment:
        self.session.add(payment)
        return self._persist(payment, commit)

    def find_by_reference(self, reference: str) -> Payment | None:
        statement = select(Payment).where(Payment.reference == reference)

        return self.session.exec(statement).first()

    def find_by_user(self, user_id: int) -> list[Payment]:
        statement = (
            select(Payment)
            .where(Payment.user_id == user_id)
            .order_by(col(Payment.id).desc())
        )

        return list(self.session.exec(statement).all())

    def find_recent(self, limit: int = 100) -> list[Payment]:
        statement = select(Payment).order_by(col(Payment.id).desc()).limit(limit)

        return list(self.session.exec(statement).all())
