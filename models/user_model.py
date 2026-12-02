from sqlmodel import Field, SQLModel

from models.enums import UserRole


class User(SQLModel, table=True):

    id: int | None = Field(default=None, primary_key=True)

    name: str

    email: str = Field(unique=True, index=True)

    # Always an argon2 hash, never the plain-text password.
    hashed_password: str

    role: str = Field(default=UserRole.STUDENT.value)

    # A local path such as /media/avatars/3-ab12.jpg, or an external URL
    # (for example a Google profile picture).
    avatar_url: str | None = Field(default=None)

    # The Google account id, set when the user signs in with Google.
    google_id: str | None = Field(default=None, index=True)
