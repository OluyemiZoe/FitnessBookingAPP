from datetime import date, datetime

from sqlalchemy import DateTime
from sqlmodel import Field, SQLModel


class Membership(SQLModel, table=True):
    """A plan a member has bought: valid between two dates, with credits."""

    id: int | None = Field(default=None, primary_key=True)

    user_id: int = Field(foreign_key="user.id", ondelete="CASCADE", index=True)

    plan_id: int | None = Field(default=None, foreign_key="plan.id", ondelete="SET NULL")

    # Copied from the plan, so editing a plan never changes what was bought.
    plan_name: str

    # None means unlimited classes.
    credits_total: int | None = Field(default=None)
    credits_used: int = Field(default=0)

    start_date: date
    end_date: date

    # "paystack" or "manual" (paid at the gym and activated by an admin).
    source: str = Field(default="paystack")

    created_at: datetime = Field(sa_type=DateTime)
