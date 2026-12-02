from datetime import date

from fastapi import APIRouter, status

from dependencies import ClassServiceDep, CurrentUser
from schemas.waitlist_schema import CancellationRead, SessionCancel
from schemas.class_schema import (
    ClassAvailability,
    ClassCreate,
    ClassRead,
    ClassUpdate,
    InstructorAssignment,
    NextAvailability
)

router = APIRouter(tags=["Classes"])


@router.post(
    "/classes",
    response_model=ClassRead,
    status_code=status.HTTP_201_CREATED
)
def create_class(
    payload: ClassCreate,
    current_user: CurrentUser,
    class_service: ClassServiceDep
):
    """Admin only."""

    return class_service.create_class(
        current_user,
        payload.title,
        payload.capacity,
        payload.instructor_id,
        payload.start_time,
        payload.end_time,
        payload.days_of_week
    )


@router.get("/classes", response_model=list[ClassRead])
def get_classes(class_service: ClassServiceDep):
    return class_service.get_all_classes()


# Declared before "/classes/{class_id}" so "next-availability" is not read
# as a class id.
@router.get("/classes/next-availability", response_model=list[NextAvailability])
def get_next_availability(class_service: ClassServiceDep):
    """Seats left in every class's next session (for the class cards)."""

    return class_service.get_next_availability()


@router.get(
    "/classes/instructor/{instructor_id}",
    response_model=list[ClassRead]
)
def get_classes_by_instructor(
    instructor_id: int,
    class_service: ClassServiceDep
):
    return class_service.get_classes_by_instructor(instructor_id)


@router.get("/classes/{class_id}", response_model=ClassRead)
def get_class(class_id: int, class_service: ClassServiceDep):
    return class_service.get_class(class_id)


@router.get(
    "/classes/{class_id}/availability",
    response_model=ClassAvailability
)
def get_class_availability(
    class_id: int,
    booking_date: date,
    class_service: ClassServiceDep
):
    """How many seats are taken and still free on a given date."""

    return class_service.get_availability(class_id, booking_date)


@router.put("/classes/{class_id}", response_model=ClassRead)
def update_class(
    class_id: int,
    payload: ClassUpdate,
    current_user: CurrentUser,
    class_service: ClassServiceDep
):
    """Admin only."""

    return class_service.update_class(
        current_user,
        class_id,
        payload.title,
        payload.instructor_id,
        payload.capacity,
        payload.start_time,
        payload.end_time,
        payload.days_of_week
    )


@router.get("/classes/{class_id}/cancellations", response_model=list[CancellationRead])
def list_cancellations(class_id: int, class_service: ClassServiceDep):
    """Upcoming sessions of this class that will not take place."""

    return class_service.list_cancellations(class_id)


@router.post(
    "/classes/{class_id}/cancellations",
    response_model=CancellationRead,
    status_code=status.HTTP_201_CREATED
)
def cancel_session(
    class_id: int,
    payload: SessionCancel,
    current_user: CurrentUser,
    class_service: ClassServiceDep
):
    """Admin only: cancel one session. Members booked into it get their class
    credit back and an email."""

    return class_service.cancel_session(
        current_user,
        class_id,
        payload.session_date,
        payload.reason
    )


@router.put("/classes/{class_id}/instructor", response_model=ClassRead)
def assign_instructor(
    class_id: int,
    payload: InstructorAssignment,
    current_user: CurrentUser,
    class_service: ClassServiceDep
):
    """Admin only."""

    return class_service.assign_instructor(
        current_user,
        class_id,
        payload.instructor_id
    )


@router.delete("/classes/{class_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_class(
    class_id: int,
    current_user: CurrentUser,
    class_service: ClassServiceDep
):
    """Admin only."""

    class_service.delete_class(current_user, class_id)
