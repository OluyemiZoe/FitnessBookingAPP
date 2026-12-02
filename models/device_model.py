from datetime import datetime

from sqlalchemy import DateTime
from sqlmodel import Field, SQLModel

from models.enums import DeviceKind


class Device(SQLModel, table=True):
    """A phone, watch or tracker a user has connected to their account."""

    id: int | None = Field(default=None, primary_key=True)

    user_id: int = Field(foreign_key="user.id", ondelete="CASCADE", index=True)

    name: str

    kind: str = Field(default=DeviceKind.PHONE.value)

    # Only a hash of the pairing token is stored, never the token itself.
    token_hash: str = Field(unique=True, index=True)

    # Plain (time-zone-less) local times, written by services/clock.py.
    created_at: datetime | None = Field(default=None, sa_type=DateTime)

    last_sync_at: datetime | None = Field(default=None, sa_type=DateTime)
