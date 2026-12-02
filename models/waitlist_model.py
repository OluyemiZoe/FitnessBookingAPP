from datetime import date, datetime

from sqlalchemy import DateTime
from sqlmodel import Field, SQLModel


class WaitlistEntry(SQLModel, table=True):
    """Someone waiting for a seat in a full class on a given date."""

    id: int | None = Field(default=None, primary_key=True)

    user_id: int = Field(foreign_key="user.id", ondelete="CASCADE", index=True)

    fitness_class_id: int = Field(
        foreign_key="fitnessclass.id",
        ondelete="CASCADE",
        index=True
    )

    booking_date: date

    created_at: datetime = Field(sa_type=DateTime)
