from datetime import timedelta

import pytest

from exceptions import (
    AuthenticationError,
    BadRequestError,
    ConflictError,
    NotFoundError,
    PermissionDeniedError
)
from models.enums import UserRole
from models.user_model import User
from security import create_access_token, decode_access_token, verify_password
from tests.conftest import PASSWORD


# ---------------------------------------------------------------- sign-up

def test_register_creates_a_student_with_a_hashed_password(user_service):
    user = user_service.register("Sharon Lucy", "Sharon@Gmail.com", PASSWORD)

    assert user.id is not None
    assert user.name == "Sharon Lucy"
    assert user.email == "sharon@gmail.com"
    assert user.role == UserRole.STUDENT
    assert user.hashed_password != PASSWORD
    assert verify_password(PASSWORD, user.hashed_password)


def test_register_rejects_a_duplicate_email_in_any_case(user_service):
    user_service.register("Sharon", "sharon@gmail.com", PASSWORD)

    with pytest.raises(ConflictError):
        user_service.register("Other", "SHARON@gmail.com", PASSWORD)


def test_register_rejects_a_short_password(user_service):
    with pytest.raises(BadRequestError):
        user_service.register("Sharon", "sharon@gmail.com", "1234")


def test_register_rejects_a_blank_name(user_service):
    with pytest.raises(BadRequestError):
        user_service.register("   ", "sharon@gmail.com", PASSWORD)


def test_admin_can_create_a_user_with_any_role(user_service, make_user):
    admin = make_user(UserRole.ADMIN)

    user = user_service.create_user(
        admin, "Coach", "coach@gmail.com", PASSWORD, UserRole.INSTRUCTOR
    )

    assert user.role == UserRole.INSTRUCTOR


def test_non_admin_cannot_create_a_user(user_service, make_user):
    student = make_user(UserRole.STUDENT)

    with pytest.raises(PermissionDeniedError):
        user_service.create_user(
            student, "Boss", "boss@gmail.com", PASSWORD, UserRole.ADMIN
        )


def test_invalid_role_is_rejected(user_service):
    with pytest.raises(BadRequestError):
        user_service.create_account("X", "x@gmail.com", PASSWORD, "manager")


def test_first_admin_is_created_only_when_none_exists(user_service, make_user):
    admin = user_service.ensure_admin_exists("Boss", "boss@gmail.com", PASSWORD)

    assert admin.role == UserRole.ADMIN
    assert user_service.ensure_admin_exists(
        "Other", "other@gmail.com", PASSWORD
    ) is None


# --------------------------------------------------------------- sessions

def test_login_returns_the_user_and_a_valid_token(user_service, make_user):
    user = make_user(email="sharon@gmail.com")

    logged_in, token = user_service.login("Sharon@Gmail.com", PASSWORD)

    assert logged_in.id == user.id
    assert decode_access_token(token) == user.id


def test_login_with_wrong_password_fails(user_service, make_user):
    make_user(email="sharon@gmail.com")

    with pytest.raises(AuthenticationError):
        user_service.login("sharon@gmail.com", "WrongPassword1")


def test_login_with_unknown_email_fails(user_service):
    with pytest.raises(AuthenticationError):
        user_service.login("nobody@gmail.com", PASSWORD)


def test_a_plain_text_password_in_the_database_cannot_log_in(
    user_service, user_repository
):
    user_repository.save(
        User(name="Old", email="old@gmail.com", hashed_password="12345678")
    )

    with pytest.raises(AuthenticationError):
        user_service.login("old@gmail.com", "12345678")


def test_token_gives_back_the_user(user_service, make_user):
    user = make_user()

    found = user_service.get_user_from_token(create_access_token(user.id))

    assert found.id == user.id


def test_bad_expired_or_orphan_tokens_are_rejected(
    user_service, user_repository, make_user
):
    user = make_user()

    with pytest.raises(AuthenticationError):
        user_service.get_user_from_token("garbage")

    with pytest.raises(AuthenticationError):
        user_service.get_user_from_token(
            create_access_token(user.id, timedelta(seconds=-5))
        )

    user_repository.delete(user.id)

    with pytest.raises(AuthenticationError):
        user_service.get_user_from_token(create_access_token(user.id))


# ---------------------------------------------------------------- reading

def test_get_user_rules(user_service, make_user):
    admin = make_user(UserRole.ADMIN)
    student = make_user()
    other = make_user()

    assert user_service.get_user(student, student.id).id == student.id
    assert user_service.get_user(admin, student.id).id == student.id

    with pytest.raises(PermissionDeniedError):
        user_service.get_user(student, other.id)

    with pytest.raises(NotFoundError):
        user_service.get_user(admin, 9999)


def test_only_admin_can_list_users_and_filter_by_role(user_service, make_user):
    admin = make_user(UserRole.ADMIN)
    student = make_user(UserRole.STUDENT)
    make_user(UserRole.INSTRUCTOR)

    assert len(user_service.list_users(admin)) == 3
    assert len(user_service.list_users(admin, UserRole.INSTRUCTOR)) == 1

    with pytest.raises(PermissionDeniedError):
        user_service.list_users(student)


def test_list_instructors_returns_only_instructors(user_service, make_user):
    make_user(UserRole.ADMIN)
    make_user(UserRole.STUDENT)
    instructor = make_user(UserRole.INSTRUCTOR)

    assert [u.id for u in user_service.list_instructors()] == [instructor.id]


# --------------------------------------------------------------- updating

def test_user_can_update_their_own_name_and_email(user_service, make_user):
    student = make_user()

    updated = user_service.update_user(
        student, student.id, name="  New Name ", email="New@Gmail.com"
    )

    assert updated.name == "New Name"
    assert updated.email == "new@gmail.com"


def test_changing_own_password_requires_the_current_one(user_service, make_user):
    student = make_user()

    with pytest.raises(BadRequestError):
        user_service.update_user(student, student.id, password="NewPassword1")

    with pytest.raises(BadRequestError):
        user_service.update_user(
            student, student.id,
            password="NewPassword1", current_password="wrong-password"
        )

    updated = user_service.update_user(
        student, student.id,
        password="NewPassword1", current_password=PASSWORD
    )

    assert verify_password("NewPassword1", updated.hashed_password)


def test_admin_can_reset_another_users_password(user_service, make_user):
    admin = make_user(UserRole.ADMIN)
    student = make_user()

    updated = user_service.update_user(
        admin, student.id, password="ResetPassword1"
    )

    assert verify_password("ResetPassword1", updated.hashed_password)


def test_cannot_update_someone_else_unless_admin(user_service, make_user):
    student = make_user()
    other = make_user()

    with pytest.raises(PermissionDeniedError):
        user_service.update_user(student, other.id, name="Hacked")


def test_updating_to_a_taken_email_changes_nothing(user_service, make_user):
    student = make_user(name="Original")
    make_user(email="taken@gmail.com")

    with pytest.raises(ConflictError):
        user_service.update_user(
            student, student.id, name="Changed", email="taken@gmail.com"
        )

    assert user_service.get_user_by_id(student.id).name == "Original"


def test_only_admin_can_change_a_role(user_service, make_user):
    admin = make_user(UserRole.ADMIN)
    student = make_user()

    with pytest.raises(PermissionDeniedError):
        user_service.update_user(student, student.id, role=UserRole.ADMIN)

    updated = user_service.update_user(
        admin, student.id, role=UserRole.INSTRUCTOR
    )

    assert updated.role == UserRole.INSTRUCTOR


def test_the_last_admin_cannot_be_demoted(user_service, make_user):
    admin = make_user(UserRole.ADMIN)

    with pytest.raises(ConflictError):
        user_service.update_user(admin, admin.id, role=UserRole.STUDENT)

    second = make_user(UserRole.ADMIN)

    updated = user_service.update_user(admin, second.id, role=UserRole.STUDENT)

    assert updated.role == UserRole.STUDENT


def test_demoting_an_instructor_frees_their_classes(
    user_service, class_repository, make_user, make_class
):
    admin = make_user(UserRole.ADMIN)
    instructor = make_user(UserRole.INSTRUCTOR)
    fitness_class = make_class(instructor=instructor)

    user_service.update_user(admin, instructor.id, role=UserRole.STUDENT)

    assert class_repository.find_by_id(fitness_class.id).instructor_id is None


def test_updating_a_missing_user_is_not_found(user_service, make_user):
    admin = make_user(UserRole.ADMIN)

    with pytest.raises(NotFoundError):
        user_service.update_user(admin, 9999, name="Ghost")


# --------------------------------------------------------------- deleting

def test_admin_can_delete_a_student_and_their_bookings(
    user_service, user_repository, booking_repository,
    make_user, make_class, make_booking
):
    admin = make_user(UserRole.ADMIN)
    student = make_user()
    make_booking(student, make_class())

    user_service.delete_user(admin, student.id)

    assert user_repository.find_by_id(student.id) is None
    assert booking_repository.find_all() == []


def test_deleting_an_instructor_leaves_their_classes_unassigned(
    user_service, class_repository, make_user, make_class
):
    admin = make_user(UserRole.ADMIN)
    instructor = make_user(UserRole.INSTRUCTOR)
    fitness_class = make_class(instructor=instructor)

    user_service.delete_user(admin, instructor.id)

    assert class_repository.find_by_id(fitness_class.id).instructor_id is None


def test_delete_user_rules(user_service, make_user):
    admin = make_user(UserRole.ADMIN)
    student = make_user()
    other = make_user()

    with pytest.raises(PermissionDeniedError):
        user_service.delete_user(student, other.id)

    with pytest.raises(BadRequestError):
        user_service.delete_user(admin, admin.id)

    with pytest.raises(NotFoundError):
        user_service.delete_user(admin, 9999)


# ----------------------------------------------------------------- google

GOOGLE = {
    "sub": "google-123",
    "email": "Sharon@Gmail.com",
    "name": "Sharon Lucy",
    "picture": "https://lh3.googleusercontent.com/a/photo"
}


def test_google_sign_in_creates_a_student(user_service):
    user, token = user_service.login_with_google(GOOGLE)

    assert user.role == UserRole.STUDENT
    assert user.email == "sharon@gmail.com"
    assert user.name == "Sharon Lucy"
    assert user.google_id == "google-123"
    assert user.avatar_url == GOOGLE["picture"]
    assert decode_access_token(token) == user.id


def test_google_sign_in_again_returns_the_same_account(user_service):
    first, _ = user_service.login_with_google(GOOGLE)
    second, _ = user_service.login_with_google(GOOGLE)

    assert first.id == second.id


def test_google_sign_in_links_an_existing_email(user_service, make_user):
    existing = make_user(UserRole.INSTRUCTOR, email="sharon@gmail.com")

    user, _ = user_service.login_with_google(GOOGLE)

    assert user.id == existing.id
    assert user.role == UserRole.INSTRUCTOR
    assert user.google_id == "google-123"


def test_google_accounts_cannot_log_in_with_a_guessed_password(user_service):
    user_service.login_with_google(GOOGLE)

    with pytest.raises(AuthenticationError):
        user_service.login("sharon@gmail.com", "Password123")


# ----------------------------------------------------------------- avatar

JPEG = b"\xff\xd8\xff\xe0" + b"0" * 200


def test_user_can_set_and_replace_their_picture(user_service, make_user, avatar_storage):
    student = make_user()

    first = user_service.set_avatar(student, JPEG).avatar_url
    first_file = avatar_storage.directory / first.rsplit("/", 1)[1]

    assert first.startswith("/media/avatars/")
    assert first_file.exists()

    second = user_service.set_avatar(student, JPEG).avatar_url

    assert second != first
    assert not first_file.exists()


def test_user_can_remove_their_picture(user_service, make_user, avatar_storage):
    student = make_user()
    url = user_service.set_avatar(student, JPEG).avatar_url

    removed = user_service.remove_avatar(student)

    assert removed.avatar_url is None
    assert not (avatar_storage.directory / url.rsplit("/", 1)[1]).exists()


def test_deleting_a_user_removes_their_picture(user_service, make_user, avatar_storage):
    admin = make_user(UserRole.ADMIN)
    student = make_user()
    url = user_service.set_avatar(student, JPEG).avatar_url

    user_service.delete_user(admin, student.id)

    assert not (avatar_storage.directory / url.rsplit("/", 1)[1]).exists()
