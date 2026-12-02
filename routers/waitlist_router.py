from fastapi import APIRouter, status

from dependencies import CurrentUser, WaitlistServiceDep
from schemas.waitlist_schema import WaitlistJoin, WaitlistRead

router = APIRouter(tags=["Waitlist"])


def _read(entry, position: int) -> WaitlistRead:
    return WaitlistRead(
        id=entry.id,
        fitness_class_id=entry.fitness_class_id,
        booking_date=entry.booking_date,
        position=position
    )


@router.post("/waitlist", response_model=WaitlistRead, status_code=status.HTTP_201_CREATED)
def join_waitlist(
    payload: WaitlistJoin,
    current_user: CurrentUser,
    waitlist_service: WaitlistServiceDep
):
    """Queue for a full class. When a seat opens you are booked automatically."""

    entry, position = waitlist_service.join(
        current_user,
        payload.fitness_class_id,
        payload.booking_date
    )

    return _read(entry, position)


@router.get("/waitlist/me", response_model=list[WaitlistRead])
def my_waitlist(current_user: CurrentUser, waitlist_service: WaitlistServiceDep):
    return [_read(entry, position) for entry, position in waitlist_service.list_mine(current_user)]


@router.delete("/waitlist/{entry_id}", status_code=status.HTTP_204_NO_CONTENT)
def leave_waitlist(
    entry_id: int,
    current_user: CurrentUser,
    waitlist_service: WaitlistServiceDep
):
    waitlist_service.leave(current_user, entry_id)
