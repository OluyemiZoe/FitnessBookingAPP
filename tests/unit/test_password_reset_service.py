from datetime import datetime, timedelta

import pytest

from exceptions import BadRequestError
from security import verify_password
from services.password_reset_service import (
    MAX_ATTEMPTS,
    MAX_REQUESTS_PER_HOUR,
    PasswordResetService
)
from tests.conftest import PASSWORD

START = datetime.combine(datetime.today().date(), datetime.min.time()).replace(hour=12)


@pytest.fixture(autouse=True)
def frozen_clock(set_now):
    set_now(START)


def test_a_code_is_issued_for_a_registered_email(reset_service, make_user):
    user = make_user(email="sharon@gmail.com")

    found, code = reset_service.request_reset("  Sharon@Gmail.com ")

    assert found.id == user.id
    assert len(code) == 6 and code.isdigit()


def test_an_unknown_email_gets_nothing(reset_service):
    assert reset_service.request_reset("nobody@gmail.com") is None


def test_the_code_is_stored_hashed(reset_service, reset_repository, make_user):
    user = make_user()

    _, code = reset_service.request_reset(user.email)

    stored = reset_repository.find_latest_for_user(user.id)

    assert code not in stored.code_hash
    assert len(stored.code_hash) == 64


def test_the_right_code_resets_the_password(reset_service, user_repository, make_user):
    user = make_user()
    _, code = reset_service.request_reset(user.email)

    reset_service.reset_password(user.email, code, "BrandNewPass1")

    assert verify_password("BrandNewPass1", user_repository.find_by_id(user.id).hashed_password)
    assert not verify_password(PASSWORD, user_repository.find_by_id(user.id).hashed_password)


def test_a_code_works_only_once(reset_service, make_user):
    user = make_user()
    _, code = reset_service.request_reset(user.email)

    reset_service.reset_password(user.email, code, "BrandNewPass1")

    with pytest.raises(BadRequestError):
        reset_service.reset_password(user.email, code, "AnotherPass22")


def test_a_wrong_code_is_rejected_and_changes_nothing(
    reset_service, user_repository, make_user
):
    user = make_user()
    _, code = reset_service.request_reset(user.email)
    wrong = "000000" if code != "000000" else "111111"

    with pytest.raises(BadRequestError) as error:
        reset_service.reset_password(user.email, wrong, "BrandNewPass1")

    assert error.value.detail == "Invalid or expired code"
    assert verify_password(PASSWORD, user_repository.find_by_id(user.id).hashed_password)


def test_all_failures_look_the_same(reset_service, make_user):
    user = make_user()

    with pytest.raises(BadRequestError) as unknown:
        reset_service.reset_password("nobody@gmail.com", "123456", "BrandNewPass1")

    with pytest.raises(BadRequestError) as no_code:
        reset_service.reset_password(user.email, "123456", "BrandNewPass1")

    assert unknown.value.detail == no_code.value.detail


def test_too_many_wrong_guesses_lock_the_code(reset_service, make_user):
    user = make_user()
    _, code = reset_service.request_reset(user.email)
    wrong = "000000" if code != "000000" else "111111"

    for _ in range(MAX_ATTEMPTS):
        with pytest.raises(BadRequestError):
            reset_service.reset_password(user.email, wrong, "BrandNewPass1")

    # Even the correct code is dead now.
    with pytest.raises(BadRequestError):
        reset_service.reset_password(user.email, code, "BrandNewPass1")


def test_a_code_expires(reset_service, make_user, set_now):
    user = make_user()
    _, code = reset_service.request_reset(user.email)

    set_now(START + timedelta(minutes=11))

    with pytest.raises(BadRequestError):
        reset_service.reset_password(user.email, code, "BrandNewPass1")


def test_a_code_still_works_just_before_it_expires(reset_service, make_user, set_now):
    user = make_user()
    _, code = reset_service.request_reset(user.email)

    set_now(START + timedelta(minutes=9))

    reset_service.reset_password(user.email, code, "BrandNewPass1")


def test_a_new_code_replaces_the_old_one(reset_service, make_user, set_now):
    user = make_user()
    _, first = reset_service.request_reset(user.email)

    set_now(START + timedelta(seconds=90))
    _, second = reset_service.request_reset(user.email)

    if first != second:
        with pytest.raises(BadRequestError):
            reset_service.reset_password(user.email, first, "BrandNewPass1")

    reset_service.reset_password(user.email, second, "BrandNewPass1")


def test_codes_cannot_be_requested_too_quickly(reset_service, make_user, set_now):
    user = make_user()

    assert reset_service.request_reset(user.email) is not None
    assert reset_service.request_reset(user.email) is None

    set_now(START + timedelta(seconds=61))

    assert reset_service.request_reset(user.email) is not None


def test_there_is_an_hourly_limit(reset_service, make_user, set_now):
    user = make_user()

    for number in range(MAX_REQUESTS_PER_HOUR):
        set_now(START + timedelta(minutes=number * 2))
        assert reset_service.request_reset(user.email) is not None

    set_now(START + timedelta(minutes=12))

    assert reset_service.request_reset(user.email) is None


def test_the_new_password_must_be_strong_enough(reset_service, make_user):
    user = make_user()
    _, code = reset_service.request_reset(user.email)

    with pytest.raises(BadRequestError):
        reset_service.reset_password(user.email, code, "short")


def test_a_code_cannot_be_used_for_another_account(reset_service, make_user):
    victim, attacker = make_user(), make_user()
    _, attacker_code = reset_service.request_reset(attacker.email)

    with pytest.raises(BadRequestError):
        reset_service.reset_password(victim.email, attacker_code, "BrandNewPass1")
