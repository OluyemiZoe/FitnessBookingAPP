from datetime import date

from pydantic import BaseModel, Field


class WaitlistJoin(BaseModel):
    fitness_class_id: int
    booking_date: date


class WaitlistRead(BaseModel):
    id: int
    fitness_class_id: int
    booking_date: date
    position: int


class SessionCancel(BaseModel):
    session_date: date
    reason: str | None = Field(default=None, max_length=200)


class CancellationRead(BaseModel):
    id: int
    fitness_class_id: int
    session_date: date
    reason: str | None = None

    model_config = {"from_attributes": True}
