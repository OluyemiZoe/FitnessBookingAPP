import pytest
from sqlalchemy.exc import IntegrityError

from models.enums import UserRole
from models.user_model import User


def test_to_save_and_find_user_by_id(user_repository):
    saved = user_repository.save(
        User(name="Sharon", email="sharon@gmail.com", hashed_password="h")
    )

    found = user_repository.find_by_id(saved.id)

    assert found.email == "sharon@gmail.com"


def test_to_find_user_by_email(user_repository, make_user):
    user = make_user(email="sharon@gmail.com")

    assert user_repository.find_by_email("sharon@gmail.com").id == user.id
    assert user_repository.find_by_email("nobody@gmail.com") is None


def test_email_must_be_unique(user_repository, make_user):
    make_user(email="sharon@gmail.com")

    with pytest.raises(IntegrityError):
        make_user(email="sharon@gmail.com")


def test_find_all_can_filter_by_role(user_repository, make_user):
    make_user(UserRole.ADMIN)
    make_user(UserRole.STUDENT)
    make_user(UserRole.STUDENT)

    assert len(user_repository.find_all()) == 3
    assert len(user_repository.find_all("student")) == 2
    assert len(user_repository.find_all("admin")) == 1


def test_count_by_role(user_repository, make_user):
    make_user(UserRole.ADMIN)
    make_user(UserRole.STUDENT)

    assert user_repository.count_by_role("admin") == 1
    assert user_repository.count_by_role("instructor") == 0


def test_delete_user(user_repository, make_user):
    user = make_user()

    assert user_repository.delete(user.id) is True
    assert user_repository.find_by_id(user.id) is None
    assert user_repository.delete(user.id) is False
