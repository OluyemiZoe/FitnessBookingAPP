from datetime import date, time
from typing import Annotated

from pydantic import BaseModel, ConfigDict, Field, StringConstraints, field_validator

from services.schedule import parse_days

Title = Annotated[
    str,
    StringConstraints(strip_whitespace=True, min_length=1, max_length=100)
]

Capacity = Annotated[int, Field(gt=0, le=1000)]

# Monday = 0 ... Sunday = 6. None / empty means every day.
Weekdays = list[Annotated[int, Field(ge=0, le=6)]] | None


class ClassCreate(BaseModel):
    title: Title
    capacity: Capacity
    instructor_id: int | None = None
    start_time: time | None = None
    end_time: time | None = None
    days_of_week: Weekdays = None


class ClassUpdate(BaseModel):
    """Full replacement of a class (PUT)."""

    title: Title
    capacity: Capacity
    instructor_id: int | None = None
    start_time: time | None = None
    end_time: time | None = None
    days_of_week: Weekdays = None


class InstructorAssignment(BaseModel):
    """Send ``null`` to leave the class without an instructor."""

    instructor_id: int | None


class ClassRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    title: str
    instructor_id: int | None
    capacity: int
    start_time: time | None = None
    end_time: time | None = None
    days_of_week: list[int] | None = None

    @field_validator("days_of_week", mode="before")
    @classmethod
    def days_from_text(cls, value):
        # Stored as "0,2,4"; sent as [0, 2, 4].
        if isinstance(value, str):
            return parse_days(value) or None

        return value or None


class NextAvailability(BaseModel):
    """Seats left in a class's next session."""

    fitness_class_id: int
    session_date: date | None  # None: no upcoming session
    capacity: int
    booked: int
    available: int


class ClassAvailability(BaseModel):
    fitness_class_id: int
    booking_date: date
    capacity: int
    booked: int
    available: int
    runs: bool = True
    cancelled: bool = False
