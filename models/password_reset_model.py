from datetime import datetime

from sqlalchemy import DateTime
from sqlmodel import Field, SQLModel


class PasswordReset(SQLModel, table=True):
    """A one-time code emailed to a user who forgot their password."""

    id: int | None = Field(default=None, primary_key=True)

    user_id: int = Field(foreign_key="user.id", ondelete="CASCADE", index=True)

    # A keyed hash of the code, never the code itself.
    code_hash: str

    # Plain (time-zone-less) local times, written by services/clock.py.
    created_at: datetime = Field(sa_type=DateTime)

    expires_at: datetime = Field(sa_type=DateTime)

    # Wrong guesses so far. The code stops working after too many.
    attempts: int = Field(default=0)
