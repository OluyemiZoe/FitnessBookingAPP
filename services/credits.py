"""Plan credits: taking one when a class is booked, giving it back on cancel."""

from datetime import date

from models.booking_model import Booking
from models.membership_model import Membership


def has_credit(membership: Membership) -> bool:
    return membership.credits_total is None or membership.credits_used < membership.credits_total


def credits_left(membership: Membership) -> int | None:
    """None means unlimited."""

    if membership.credits_total is None:
        return None

    return max(membership.credits_total - membership.credits_used, 0)


def pick_membership(membership_repository, user_id: int, day: date) -> Membership | None:
    """The plan to use for a class on ``day``: valid that day, with credit,
    ending soonest (so plans that are about to run out get used first)."""

    if membership_repository is None:
        return None

    for membership in membership_repository.find_valid_on(user_id, day):
        if has_credit(membership):
            return membership

    return None


def consume(membership_repository, membership: Membership, booking: Booking) -> None:
    """Attach the plan to the booking and, for limited plans, spend a credit.
    Nothing is committed here: the caller saves the booking."""

    booking.membership_id = membership.id

    if membership.credits_total is not None:
        membership.credits_used += 1
        booking.credit_used = True
        membership_repository.save(membership, commit=False)


def refund(membership_repository, booking: Booking) -> bool:
    """Give the credit back, once. Returns True if a credit was returned.
    Nothing is committed here: the caller saves the booking."""

    if membership_repository is None or not booking.credit_used or not booking.membership_id:
        return False

    membership = membership_repository.find_by_id(booking.membership_id)

    booking.credit_used = False

    if membership is None:
        return False

    membership.credits_used = max(membership.credits_used - 1, 0)
    membership_repository.save(membership, commit=False)

    return True
