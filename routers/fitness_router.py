from datetime import date
from typing import Annotated

from fastapi import APIRouter, Header, status

from dependencies import CurrentUser, FitnessServiceDep
from schemas.fitness_schema import (
    ActivityRead,
    ActivityValues,
    DeviceConnected,
    DeviceCreate,
    DeviceRead,
    SyncRequest,
    SyncResult
)

router = APIRouter(tags=["Fitness tracking"])


@router.post(
    "/devices",
    response_model=DeviceConnected,
    status_code=status.HTTP_201_CREATED
)
def connect_device(
    payload: DeviceCreate,
    current_user: CurrentUser,
    fitness_service: FitnessServiceDep
):
    """Connect a phone, watch or tracker. The pairing token in the response
    is shown only once: copy it into the device or app that will sync."""

    device, token = fitness_service.connect_device(
        current_user,
        payload.name,
        payload.kind
    )

    return DeviceConnected(**DeviceRead.model_validate(device).model_dump(), token=token)


@router.get("/devices", response_model=list[DeviceRead])
def list_devices(current_user: CurrentUser, fitness_service: FitnessServiceDep):
    return fitness_service.list_devices(current_user)


@router.delete("/devices/{device_id}", status_code=status.HTTP_204_NO_CONTENT)
def disconnect_device(
    device_id: int,
    current_user: CurrentUser,
    fitness_service: FitnessServiceDep
):
    fitness_service.disconnect_device(current_user, device_id)


@router.get("/activity", response_model=list[ActivityRead])
def list_activity(
    current_user: CurrentUser,
    fitness_service: FitnessServiceDep,
    start: date | None = None,
    end: date | None = None
):
    return fitness_service.list_activity(current_user, start, end)


@router.put("/activity/{record_date}", response_model=ActivityRead)
def log_activity(
    record_date: date,
    payload: ActivityValues,
    current_user: CurrentUser,
    fitness_service: FitnessServiceDep
):
    """Log (or correct) your own activity for one day."""

    return fitness_service.record_manual(
        current_user,
        record_date,
        payload.model_dump(exclude_none=True)
    )


@router.delete("/activity/{record_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_activity(
    record_id: int,
    current_user: CurrentUser,
    fitness_service: FitnessServiceDep
):
    fitness_service.delete_activity(current_user, record_id)


@router.post("/sync/activity", response_model=SyncResult)
def sync_activity(
    payload: SyncRequest,
    x_device_token: Annotated[str, Header()],
    fitness_service: FitnessServiceDep
):
    """Called by a connected device (not by the website). Authenticated with
    the device's pairing token in the ``X-Device-Token`` header."""

    records = [record.model_dump(exclude_none=True) for record in payload.records]

    return SyncResult(synced=fitness_service.sync_from_device(x_device_token, records))
