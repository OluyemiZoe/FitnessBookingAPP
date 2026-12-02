from dataclasses import dataclass

from config import settings


@dataclass(frozen=True)
class BookingPolicy:
    """The gym's booking rules."""

    # True: a student needs an active plan to book, and the booking is
    # accepted automatically. False: bookings wait for an admin.
    require_membership: bool = False

    # Cancel at least this many hours before the class to get the credit back.
    cancel_hours: int = 2

    @classmethod
    def from_settings(cls) -> "BookingPolicy":
        return cls(settings.require_membership, settings.cancel_hours)
