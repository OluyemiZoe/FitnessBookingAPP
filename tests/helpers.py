from datetime import date, timedelta


def days_from_now(days: int = 1) -> date:
    return date.today() + timedelta(days=days)
