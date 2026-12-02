from datetime import date

from pydantic import BaseModel, ConfigDict

from models.enums import BookingStatus


class BookingCreate(BaseModel):
    fitness_class_id: int
    booking_date: date

    # Only used when an admin books on behalf of a student.
    student_id: int | None = None


class BookingUpdate(BaseModel):
    """Reschedule: send the class and/or the date you want to change."""

    fitness_class_id: int | None = None
    booking_date: date | None = None


class BookingRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    student_id: int
    fitness_class_id: int
    booking_date: date
    status: BookingStatus
    membership_id: int | None = None
    credit_used: bool | None = None
