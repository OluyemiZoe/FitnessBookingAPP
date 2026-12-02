from datetime import date, datetime
from typing import Annotated

from pydantic import BaseModel, ConfigDict, Field, StringConstraints

from models.enums import DeviceKind


class ActivityValues(BaseModel):
    """Any of these may be sent; the ones left out keep their saved value."""

    steps: int | None = Field(default=None, ge=0, le=200_000)
    calories: int | None = Field(default=None, ge=0, le=20_000)
    active_minutes: int | None = Field(default=None, ge=0, le=1_440)
    distance_km: float | None = Field(default=None, ge=0, le=500)
    avg_heart_rate: int | None = Field(default=None, ge=20, le=250)
    sleep_minutes: int | None = Field(default=None, ge=0, le=1_440)


class ActivityRecordIn(ActivityValues):
    record_date: date


class SyncRequest(BaseModel):
    records: list[ActivityRecordIn] = Field(min_length=1, max_length=60)


class SyncResult(BaseModel):
    synced: int


class ActivityRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    record_date: date
    steps: int
    calories: int
    active_minutes: int
    distance_km: float
    avg_heart_rate: int | None
    sleep_minutes: int | None
    source: str


class DeviceCreate(BaseModel):
    name: Annotated[
        str,
        StringConstraints(strip_whitespace=True, min_length=1, max_length=60)
    ]
    kind: DeviceKind = DeviceKind.PHONE


class DeviceRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    kind: DeviceKind
    created_at: datetime | None = None
    last_sync_at: datetime | None = None


class DeviceConnected(DeviceRead):
    """Returned once, when a device is connected. The token is shown only now."""

    token: str
