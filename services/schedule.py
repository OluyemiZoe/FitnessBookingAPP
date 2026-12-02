"""When does a class session start and end, and has it finished?

A class has optional daily start / end times and optional weekdays. A booking
is for the class on a given date, so that booking's session ends at
``date + class.end_time``. A class without an end time is treated as running
until the end of the day, and one without weekdays runs every day.
"""

from datetime import date, datetime, time, timedelta

import clock

END_OF_DAY = time(23, 59, 59)
START_OF_DAY = time(0, 0)

WEEKDAY_NAMES = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]


def parse_days(value: str | None) -> list[int]:
    """"0,2,4" -> [0, 2, 4]. None or "" -> [] (every day)."""

    if not value:
        return []

    return sorted({int(part) for part in value.split(",") if part.strip() != ""})


def format_days(days: list[int] | None) -> str | None:
    if not days:
        return None

    return ",".join(str(day) for day in sorted(set(days)))


def runs_on(fitness_class, session_date: date) -> bool:
    days = parse_days(fitness_class.days_of_week)

    return not days or session_date.weekday() in days


def session_start(fitness_class, session_date: date) -> datetime:
    return datetime.combine(session_date, fitness_class.start_time or START_OF_DAY)


def session_end(fitness_class, session_date: date) -> datetime:
    return datetime.combine(session_date, fitness_class.end_time or END_OF_DAY)


def has_ended(fitness_class, session_date: date) -> bool:
    return session_end(fitness_class, session_date) <= clock.now()


def next_session_date(fitness_class, cancelled: frozenset | set = frozenset(), horizon: int = 60):
    """The next session that is on a running day, not cancelled and not over.

    Returns None when there is none in the next ``horizon`` days.
    """

    today = clock.today()

    for offset in range(horizon):
        day = today + timedelta(days=offset)

        if not runs_on(fitness_class, day) or day in cancelled:
            continue

        if has_ended(fitness_class, day):
            continue

        return day

    return None
