"""Send the class reminders that are due right now, then exit.

The API already does this every 15 minutes while it runs. Use this script
instead (from cron / a scheduler) if you set REMINDERS_ENABLED=false:

    python -m scripts.send_reminders
"""

from bootstrap import run_reminders
from config import settings
from database import database
from dependencies import get_notifier


def main() -> None:
    database.create_tables()

    sent = run_reminders(database, get_notifier(), settings.reminder_hours)

    print(f"Sent {sent} reminder(s).")


if __name__ == "__main__":
    main()
