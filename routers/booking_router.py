from datetime import date
from typing import Annotated

from fastapi import APIRouter, Query, status

from dependencies import BookingServiceDep, CurrentUser
from models.enums import BookingStatus
from schemas.booking_schema import BookingCreate, BookingRead, BookingUpdate

router = APIRouter(tags=["Bookings"])


@router.post(
    "/bookings",
    response_model=BookingRead,
    status_code=status.HTTP_201_CREATED
)
def create_booking(
    payload: BookingCreate,
    current_user: CurrentUser,
    booking_service: BookingServiceDep
):
    """Students book for themselves; admins may pass ``student_id``."""

    return booking_service.create_booking(
        current_user,
        payload.fitness_class_id,
        payload.booking_date,
        payload.student_id
    )


@router.get("/bookings", response_model=list[BookingRead])
def list_bookings(
    current_user: CurrentUser,
    booking_service: BookingServiceDep,
    fitness_class_id: int | None = None,
    booking_status: Annotated[
        BookingStatus | None,
        Query(alias="status")
    ] = None,
    booking_date: date | None = None
):
    """Admins see every booking, instructors the bookings of their classes,
    students their own."""

    return booking_service.list_bookings(
        current_user,
        fitness_class_id=fitness_class_id,
        status=booking_status,
        booking_date=booking_date
    )


@router.get("/bookings/{booking_id}", response_model=BookingRead)
def get_booking(
    booking_id: int,
    current_user: CurrentUser,
    booking_service: BookingServiceDep
):
    return booking_service.get_booking(current_user, booking_id)


@router.patch("/bookings/{booking_id}", response_model=BookingRead)
def update_booking(
    booking_id: int,
    payload: BookingUpdate,
    current_user: CurrentUser,
    booking_service: BookingServiceDep
):
    """Reschedule a booking to another class and/or date."""

    return booking_service.update_booking(
        current_user,
        booking_id,
        fitness_class_id=payload.fitness_class_id,
        booking_date=payload.booking_date
    )


@router.post("/bookings/{booking_id}/accept", response_model=BookingRead)
def accept_booking(
    booking_id: int,
    current_user: CurrentUser,
    booking_service: BookingServiceDep
):
    """Admin only."""

    return booking_service.accept_booking(current_user, booking_id)


@router.post("/bookings/{booking_id}/decline", response_model=BookingRead)
def decline_booking(
    booking_id: int,
    current_user: CurrentUser,
    booking_service: BookingServiceDep
):
    """Admin only."""

    return booking_service.decline_booking(current_user, booking_id)


@router.post("/bookings/{booking_id}/cancel", response_model=BookingRead)
def cancel_booking(
    booking_id: int,
    current_user: CurrentUser,
    booking_service: BookingServiceDep
):
    """The student who owns the booking, or an admin."""

    return booking_service.cancel_booking(current_user, booking_id)


@router.delete("/bookings/{booking_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_booking(
    booking_id: int,
    current_user: CurrentUser,
    booking_service: BookingServiceDep
):
    """Admin only: permanently remove the record."""

    booking_service.delete_booking(current_user, booking_id)
