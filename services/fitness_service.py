import hashlib
import secrets
from datetime import date

import clock
from exceptions import (
    AuthenticationError,
    BadRequestError,
    ConflictError,
    NotFoundError
)
from models.activity_model import ActivityRecord
from models.device_model import Device
from models.enums import DeviceKind
from models.user_model import User

MAX_DEVICES_PER_USER = 10
MAX_RECORDS_PER_SYNC = 60

# Sensible limits for one day of data (also guards against bad devices).
LIMITS = {
    "steps": (0, 200_000),
    "calories": (0, 20_000),
    "active_minutes": (0, 1_440),
    "distance_km": (0, 500),
    "avg_heart_rate": (20, 250),
    "sleep_minutes": (0, 1_440)
}


def hash_token(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()


class FitnessService:
    """Connected devices and the daily activity history of a user."""

    def __init__(self, device_repository, activity_repository):
        self.device_repository = device_repository
        self.activity_repository = activity_repository

    # ------------------------------------------------------------ devices

    def connect_device(
        self,
        actor: User,
        name: str,
        kind: DeviceKind | str = DeviceKind.PHONE
    ) -> tuple[Device, str]:
        """Register a device. The pairing token is returned ONCE; only its
        hash is stored, so it cannot be shown again."""

        name = (name or "").strip()

        if not name:
            raise BadRequestError("Give the device a name")

        if len(name) > 60:
            raise BadRequestError("The device name is too long")

        try:
            kind = DeviceKind(kind)
        except ValueError as error:
            raise BadRequestError("Device kind must be phone, watch or tracker") from error

        if len(self.device_repository.find_by_user(actor.id)) >= MAX_DEVICES_PER_USER:
            raise ConflictError(
                f"You can connect at most {MAX_DEVICES_PER_USER} devices"
            )

        token = f"fb_{secrets.token_urlsafe(24)}"

        device = self.device_repository.save(
            Device(
                user_id=actor.id,
                name=name,
                kind=kind.value,
                token_hash=hash_token(token),
                created_at=clock.now()
            )
        )

        return device, token

    def list_devices(self, actor: User) -> list[Device]:
        return self.device_repository.find_by_user(actor.id)

    def disconnect_device(self, actor: User, device_id: int) -> None:
        device = self.device_repository.find_by_id(device_id)

        # Someone else's device looks the same as a missing one.
        if device is None or device.user_id != actor.id:
            raise NotFoundError("Device not found")

        self.device_repository.delete(device_id)

    # ----------------------------------------------------------- activity

    def record_manual(
        self,
        actor: User,
        record_date: date,
        values: dict
    ) -> ActivityRecord:
        return self._upsert(actor.id, record_date, values, "manual", None)

    def sync_from_device(self, token: str, records: list[dict]) -> int:
        """Store the records a device sends. ``records`` are dicts holding
        ``record_date`` plus any of the activity fields."""

        device = self.device_repository.find_by_token_hash(hash_token(token or ""))

        if device is None:
            raise AuthenticationError("Invalid device token")

        if not records:
            raise BadRequestError("No records to sync")

        if len(records) > MAX_RECORDS_PER_SYNC:
            raise BadRequestError(
                f"Send at most {MAX_RECORDS_PER_SYNC} days per sync"
            )

        for record in records:
            values = {key: value for key, value in record.items() if key != "record_date"}

            self._upsert(device.user_id, record["record_date"], values, "device", device.id)

        device.last_sync_at = clock.now()
        self.device_repository.save(device)

        return len(records)

    def list_activity(
        self,
        actor: User,
        start: date | None = None,
        end: date | None = None
    ) -> list[ActivityRecord]:
        return self.activity_repository.find_range(actor.id, start, end)

    def delete_activity(self, actor: User, record_id: int) -> None:
        record = self.activity_repository.find_by_id(record_id)

        if record is None or record.user_id != actor.id:
            raise NotFoundError("Record not found")

        self.activity_repository.delete(record_id)

    # ------------------------------------------------------------ helpers

    def _upsert(
        self,
        user_id: int,
        record_date: date,
        values: dict,
        source: str,
        device_id: int | None
    ) -> ActivityRecord:
        if record_date > clock.today():
            raise BadRequestError("You cannot log activity for a future date")

        values = {key: value for key, value in values.items() if value is not None}
        self._validate(values)

        record = self.activity_repository.find_by_user_and_date(user_id, record_date)

        if record is None:
            record = ActivityRecord(user_id=user_id, record_date=record_date)

        # Fields that were not sent keep their current value.
        for key, value in values.items():
            setattr(record, key, value)

        record.source = source
        record.device_id = device_id

        return self.activity_repository.save(record)

    @staticmethod
    def _validate(values: dict) -> None:
        for key, value in values.items():
            if key not in LIMITS:
                raise BadRequestError(f"Unknown field: {key}")

            low, high = LIMITS[key]

            if not low <= value <= high:
                raise BadRequestError(f"{key} must be between {low} and {high}")
