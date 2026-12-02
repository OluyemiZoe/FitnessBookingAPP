"""First-run setup: make sure there is at least one admin account."""

import asyncio
import logging

from sqlmodel import Session

from config import Settings
from database import Database
from exceptions import AppError
from repositories.booking_repository import BookingRepository
from repositories.class_repository import ClassRepository
from repositories.user_repository import UserRepository
from services.reminder_service import ReminderService
from services.user_service import UserService

logger = logging.getLogger(__name__)


def build_user_service(session: Session) -> UserService:
    return UserService(
        UserRepository(session),
        ClassRepository(session),
        BookingRepository(session)
    )


def ensure_admin(database: Database, settings: Settings) -> None:
    """Create the admin described by ADMIN_EMAIL / ADMIN_PASSWORD.

    Does nothing when those variables are not set or when an admin already
    exists, so it is safe to run on every start-up.
    """

    if not settings.admin_email or not settings.admin_password:
        return

    with Session(database.engine) as session:
        service = build_user_service(session)

        try:
            admin = service.ensure_admin_exists(
                settings.admin_name,
                settings.admin_email,
                settings.admin_password
            )
        except AppError as error:
            logger.error("Could not create the initial admin: %s", error.detail)
            return

        if admin is not None:
            logger.info("Created initial admin account %s", admin.email)


def run_reminders(database: Database, notifier, hours_ahead: int) -> int:
    """Send every class reminder that is due now (once per booking)."""

    with Session(database.engine) as session:
        service = ReminderService(
            BookingRepository(session),
            ClassRepository(session),
            UserRepository(session),
            notifier,
            hours_ahead
        )

        return service.send_due()


async def reminder_loop(database: Database, notifier, hours_ahead: int, interval_seconds: int = 900):
    """Check for due reminders every 15 minutes while the server runs."""

    await asyncio.sleep(60)

    while True:
        try:
            sent = await asyncio.to_thread(run_reminders, database, notifier, hours_ahead)

            if sent:
                logger.info("Sent %s class reminder(s)", sent)
        except Exception:  # noqa: BLE001 - the loop must never die
            logger.exception("Sending reminders failed")

        await asyncio.sleep(interval_seconds)
