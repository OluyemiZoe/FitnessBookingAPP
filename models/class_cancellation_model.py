from datetime import date, datetime

from sqlalchemy import DateTime
from sqlmodel import Field, SQLModel


class ClassCancellation(SQLModel, table=True):
    """One session of a class that will not take place (holiday, illness...)."""

    id: int | None = Field(default=None, primary_key=True)

    fitness_class_id: int = Field(
        foreign_key="fitnessclass.id",
        ondelete="CASCADE",
        index=True
    )

    session_date: date

    reason: str | None = Field(default=None)

    created_at: datetime = Field(sa_type=DateTime)
