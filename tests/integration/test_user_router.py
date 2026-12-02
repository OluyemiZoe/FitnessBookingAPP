from models.enums import UserRole
from tests.conftest import PASSWORD


def test_admin_can_list_users_and_filter_by_role(client, auth, make_user):
    admin = make_user(UserRole.ADMIN)
    make_user(UserRole.STUDENT)
    make_user(UserRole.INSTRUCTOR)

    everyone = client.get("/users", headers=auth(admin))
    instructors = client.get(
        "/users", params={"role": "instructor"}, headers=auth(admin)
    )

    assert everyone.status_code == 200
    assert len(everyone.json()) == 3
    assert "hashed_password" not in everyone.json()[0]
    assert len(instructors.json()) == 1


def test_student_cannot_list_users(client, auth, make_user):
    response = client.get("/users", headers=auth(make_user()))

    assert response.status_code == 403


def test_admin_can_create_an_instructor(client, auth, make_user):
    admin = make_user(UserRole.ADMIN)

    response = client.post(
        "/users",
        json={
            "name": "Coach Kay",
            "email": "kay@gmail.com",
            "password": PASSWORD,
            "role": "instructor"
        },
        headers=auth(admin)
    )

    assert response.status_code == 201
    assert response.json()["role"] == "instructor"


def test_student_cannot_create_an_admin(client, auth, make_user):
    response = client.post(
        "/users",
        json={
            "name": "Sneaky",
            "email": "sneaky@gmail.com",
            "password": PASSWORD,
            "role": "admin"
        },
        headers=auth(make_user())
    )

    assert response.status_code == 403


def test_get_user_rules(client, auth, make_user):
    admin = make_user(UserRole.ADMIN)
    student = make_user()
    other = make_user()

    assert client.get(f"/users/{student.id}", headers=auth(student)).status_code == 200
    assert client.get(f"/users/{student.id}", headers=auth(admin)).status_code == 200
    assert client.get(f"/users/{other.id}", headers=auth(student)).status_code == 403
    assert client.get("/users/9999", headers=auth(admin)).status_code == 404
    assert client.get(f"/users/{student.id}").status_code == 401


def test_user_can_update_their_own_profile(client, auth, make_user):
    student = make_user()

    response = client.patch(
        f"/users/{student.id}",
        json={"name": "New Name"},
        headers=auth(student)
    )

    assert response.status_code == 200
    assert response.json()["name"] == "New Name"


def test_user_cannot_promote_themselves(client, auth, make_user):
    student = make_user()

    response = client.patch(
        f"/users/{student.id}",
        json={"role": "admin"},
        headers=auth(student)
    )

    assert response.status_code == 403


def test_user_cannot_update_someone_else(client, auth, make_user):
    student = make_user()
    other = make_user()

    response = client.patch(
        f"/users/{other.id}",
        json={"name": "Hacked"},
        headers=auth(student)
    )

    assert response.status_code == 403


def test_admin_can_change_a_role(client, auth, make_user):
    admin = make_user(UserRole.ADMIN)
    student = make_user()

    response = client.patch(
        f"/users/{student.id}",
        json={"role": "instructor"},
        headers=auth(admin)
    )

    assert response.status_code == 200
    assert response.json()["role"] == "instructor"


def test_password_change_needs_the_current_password(client, auth, make_user):
    student = make_user(email="sharon@gmail.com")

    rejected = client.patch(
        f"/users/{student.id}",
        json={"password": "NewPassword1"},
        headers=auth(student)
    )
    accepted = client.patch(
        f"/users/{student.id}",
        json={"password": "NewPassword1", "current_password": PASSWORD},
        headers=auth(student)
    )
    login = client.post(
        "/login",
        json={"email": "sharon@gmail.com", "password": "NewPassword1"}
    )

    assert rejected.status_code == 400
    assert accepted.status_code == 200
    assert login.status_code == 200


def test_admin_can_delete_a_user(client, auth, make_user):
    admin = make_user(UserRole.ADMIN)
    student = make_user()

    response = client.delete(f"/users/{student.id}", headers=auth(admin))

    assert response.status_code == 204
    assert client.get(f"/users/{student.id}", headers=auth(admin)).status_code == 404


def test_delete_user_rules(client, auth, make_user):
    admin = make_user(UserRole.ADMIN)
    student = make_user()
    other = make_user()

    assert client.delete(f"/users/{other.id}", headers=auth(student)).status_code == 403
    assert client.delete(f"/users/{admin.id}", headers=auth(admin)).status_code == 400
    assert client.delete("/users/9999", headers=auth(admin)).status_code == 404


def test_instructor_list_is_public_and_only_shows_names(client, make_user):
    make_user(UserRole.STUDENT)
    coach = make_user(UserRole.INSTRUCTOR, name="Coach Kay")

    response = client.get("/instructors")

    assert response.status_code == 200
    assert response.json() == [{"id": coach.id, "name": "Coach Kay", "avatar_url": None}]
