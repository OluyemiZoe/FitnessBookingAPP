from datetime import datetime

from sqlalchemy import DateTime
from sqlmodel import Field, SQLModel

from models.enums import PaymentStatus


class Payment(SQLModel, table=True):
    """A payment attempt. Kept (without the user) even if the user is deleted,
    because money records have to be retained."""

    id: int | None = Field(default=None, primary_key=True)

    user_id: int | None = Field(
        default=None,
        foreign_key="user.id",
        ondelete="SET NULL",
        index=True
    )

    plan_id: int | None = Field(default=None, foreign_key="plan.id", ondelete="SET NULL")

    # Snapshot of the plan at the time of purchase.
    plan_name: str
    plan_credits: int | None = Field(default=None)
    plan_duration_days: int

    # The unique code that ties our record to Paystack's.
    reference: str = Field(unique=True, index=True)

    amount_kobo: int
    currency: str = Field(default="NGN")

    status: str = Field(default=PaymentStatus.PENDING.value)

    # "paystack" or "manual"
    provider: str = Field(default="paystack")

    created_at: datetime = Field(sa_type=DateTime)
    paid_at: datetime | None = Field(default=None, sa_type=DateTime)

    membership_id: int | None = Field(
        default=None,
        foreign_key="membership.id",
        ondelete="SET NULL"
    )
