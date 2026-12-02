from datetime import time

from sqlmodel import Field, SQLModel


class FitnessClass(SQLModel, table=True):

    id: int | None = Field(default=None, primary_key=True)

    title: str

    # None means the class has no instructor assigned yet.
    instructor_id: int | None = Field(
        default=None,
        foreign_key="user.id",
        index=True
    )

    # Maximum number of active bookings for any single date.
    capacity: int

    # Daily session times. Optional: a class without them runs all day.
    start_time: time | None = Field(default=None)
    end_time: time | None = Field(default=None)

    # Days the class runs, as "0,2,4" (Monday = 0 ... Sunday = 6).
    # Empty / None means every day.
    days_of_week: str | None = Field(default=None)
