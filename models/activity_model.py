from datetime import date

from sqlmodel import Field, SQLModel


class ActivityRecord(SQLModel, table=True):
    """One day of fitness data for one user."""

    id: int | None = Field(default=None, primary_key=True)

    user_id: int = Field(foreign_key="user.id", ondelete="CASCADE", index=True)

    # The device that reported it, or None for manual entries.
    device_id: int | None = Field(
        default=None,
        foreign_key="device.id",
        ondelete="SET NULL"
    )

    record_date: date = Field(index=True)

    steps: int = Field(default=0)
    calories: int = Field(default=0)
    active_minutes: int = Field(default=0)
    distance_km: float = Field(default=0.0)
    avg_heart_rate: int | None = Field(default=None)
    sleep_minutes: int | None = Field(default=None)

    # "manual" or "device"
    source: str = Field(default="manual")
