from datetime import timedelta

from security import (
    create_access_token,
    decode_access_token,
    hash_password,
    verify_password
)


def test_password_is_hashed_and_verifiable():
    hashed = hash_password("Password123")

    assert hashed != "Password123"
    assert verify_password("Password123", hashed)
    assert not verify_password("WrongPassword", hashed)


def test_plain_text_value_is_never_accepted_as_a_hash():
    assert not verify_password("1234", "1234")


def test_access_token_round_trip():
    token = create_access_token(42)

    assert decode_access_token(token) == 42


def test_expired_token_is_rejected():
    token = create_access_token(42, timedelta(seconds=-5))

    assert decode_access_token(token) is None


def test_garbage_token_is_rejected():
    assert decode_access_token("not-a-token") is None
