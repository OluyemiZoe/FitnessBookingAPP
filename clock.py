"""The current time in the gym's own time zone (config.TIMEZONE).

All session times are local wall-clock times, so "has this class ended?" must
be answered in that zone, not in the server's. Tests replace ``now`` to
control time.
"""

from datetime import date, datetime
from zoneinfo import ZoneInfo

from config import settings


def now() -> datetime:
    """Naive local time (no tzinfo), comparable with a date + class time."""

    return datetime.now(ZoneInfo(settings.timezone)).replace(tzinfo=None)


def today() -> date:
    return now().date()
