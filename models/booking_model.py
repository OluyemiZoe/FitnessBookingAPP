from datetime import date, datetime

from sqlalchemy import DateTime
from sqlmodel import Field, SQLModel

from models.enums import BookingStatus


class Booking(SQLModel, table=True):

    id: int | None = Field(default=None, primary_key=True)

    student_id: int = Field(foreign_key="user.id", index=True)

    fitness_class_id: int = Field(
        foreign_key="fitnessclass.id",
        index=True
    )

    # The day of the class session the student is booked into.
    booking_date: date

    status: str = Field(default=BookingStatus.PENDING.value)

    # The plan this booking was paid with (None for admin / approval bookings).
    membership_id: int | None = Field(
        default=None,
        foreign_key="membership.id",
        ondelete="SET NULL"
    )

    # True while this booking is holding one of the plan's class credits.
    credit_used: bool | None = Field(default=False)

    # Set when the "your class is tomorrow" email has been sent.
    reminder_sent_at: datetime | None = Field(default=None, sa_type=DateTime)
