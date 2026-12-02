from collections.abc import Iterator

from sqlalchemy import event
from sqlalchemy.pool import StaticPool
from sqlmodel import Session, create_engine

from config import settings

# Import the models so SQLModel knows about all our tables.
from models.user_model import User  # noqa: F401
from models.class_model import FitnessClass  # noqa: F401
from models.booking_model import Booking  # noqa: F401
from models.device_model import Device  # noqa: F401
from models.activity_model import ActivityRecord  # noqa: F401
from models.password_reset_model import PasswordReset  # noqa: F401
from models.plan_model import Plan  # noqa: F401
from models.membership_model import Membership  # noqa: F401
from models.payment_model import Payment  # noqa: F401
from models.waitlist_model import WaitlistEntry  # noqa: F401
from models.class_cancellation_model import ClassCancellation  # noqa: F401
from migrations import upgrade_schema


def _enable_sqlite_foreign_keys(dbapi_connection, connection_record):
    # SQLite ignores foreign keys unless this is switched on per connection.
    cursor = dbapi_connection.cursor()
    cursor.execute("PRAGMA foreign_keys=ON")
    cursor.close()


class Database:

    def __init__(self, url: str | None = None):
        url = url or settings.database_url

        # An in-memory SQLite database lives and dies with a single
        # connection, so every session has to share that one connection.
        if url in ("sqlite://", "sqlite:///:memory:"):
            self.engine = create_engine(
                url,
                connect_args={"check_same_thread": False},
                poolclass=StaticPool
            )

        # A normal SQLite file.
        elif url.startswith("sqlite"):
            self.engine = create_engine(
                url,
                connect_args={"check_same_thread": False}
            )

        # Other databases such as MySQL or PostgreSQL.
        else:
            self.engine = create_engine(url, pool_pre_ping=True)

        if self.engine.dialect.name == "sqlite":
            event.listen(
                self.engine,
                "connect",
                _enable_sqlite_foreign_keys
            )

    def create_tables(self) -> None:
        """Create missing tables and add missing columns (see migrations.py)."""

        upgrade_schema(self.engine)

    def get_session(self) -> Iterator[Session]:
        with Session(self.engine) as session:
            yield session


# The one shared database for the running application.
database = Database()
