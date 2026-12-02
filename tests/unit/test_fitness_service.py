from datetime import date, timedelta

import pytest

from exceptions import (
    AuthenticationError,
    BadRequestError,
    ConflictError,
    NotFoundError
)
from services.fitness_service import MAX_DEVICES_PER_USER

TODAY = date.today()
YESTERDAY = TODAY - timedelta(days=1)


def test_connecting_a_device_returns_a_one_time_token(fitness_service, make_user):
    student = make_user()

    device, token = fitness_service.connect_device(student, "My phone", "phone")

    assert token.startswith("fb_")
    assert device.token_hash != token
    assert [d.id for d in fitness_service.list_devices(student)] == [device.id]


def test_device_rules(fitness_service, make_user):
    student = make_user()

    with pytest.raises(BadRequestError):
        fitness_service.connect_device(student, "  ")

    with pytest.raises(BadRequestError):
        fitness_service.connect_device(student, "Thing", "toaster")

    for number in range(MAX_DEVICES_PER_USER):
        fitness_service.connect_device(student, f"Device {number}")

    with pytest.raises(ConflictError):
        fitness_service.connect_device(student, "One too many")


def test_only_the_owner_can_disconnect_a_device(fitness_service, make_user):
    owner, other = make_user(), make_user()
    device, _ = fitness_service.connect_device(owner, "Phone")

    with pytest.raises(NotFoundError):
        fitness_service.disconnect_device(other, device.id)

    fitness_service.disconnect_device(owner, device.id)

    assert fitness_service.list_devices(owner) == []


def test_a_device_can_sync_activity_with_its_token(fitness_service, make_user):
    student = make_user()
    device, token = fitness_service.connect_device(student, "Phone")

    synced = fitness_service.sync_from_device(
        token,
        [
            {"record_date": YESTERDAY, "steps": 8000, "calories": 400},
            {"record_date": TODAY, "steps": 3000}
        ]
    )

    records = fitness_service.list_activity(student)

    assert synced == 2
    assert [r.steps for r in records] == [8000, 3000]
    assert records[0].source == "device"
    assert records[0].device_id == device.id


def test_syncing_the_same_day_again_updates_only_the_sent_fields(
    fitness_service, make_user
):
    student = make_user()
    _, token = fitness_service.connect_device(student, "Phone")

    fitness_service.sync_from_device(token, [{"record_date": TODAY, "steps": 1000, "calories": 90}])
    fitness_service.sync_from_device(token, [{"record_date": TODAY, "steps": 5000}])

    (record,) = fitness_service.list_activity(student)

    assert record.steps == 5000
    assert record.calories == 90


def test_bad_tokens_and_bad_data_are_rejected(fitness_service, make_user):
    student = make_user()
    _, token = fitness_service.connect_device(student, "Phone")

    with pytest.raises(AuthenticationError):
        fitness_service.sync_from_device("fb_wrong", [{"record_date": TODAY, "steps": 1}])

    with pytest.raises(BadRequestError):
        fitness_service.sync_from_device(token, [{"record_date": TODAY + timedelta(days=2), "steps": 1}])

    with pytest.raises(BadRequestError):
        fitness_service.sync_from_device(token, [{"record_date": TODAY, "steps": -5}])

    with pytest.raises(BadRequestError):
        fitness_service.sync_from_device(token, [])


def test_manual_logging_range_and_delete(fitness_service, make_user):
    student, other = make_user(), make_user()

    fitness_service.record_manual(student, YESTERDAY, {"steps": 4000, "avg_heart_rate": 70})
    today = fitness_service.record_manual(student, TODAY, {"steps": 6000})

    assert [r.steps for r in fitness_service.list_activity(student, start=TODAY)] == [6000]
    assert fitness_service.list_activity(other) == []

    with pytest.raises(NotFoundError):
        fitness_service.delete_activity(other, today.id)

    fitness_service.delete_activity(student, today.id)

    assert len(fitness_service.list_activity(student)) == 1
