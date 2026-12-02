from models.enums import UserRole
from tests.helpers import days_from_now


def book(client, headers, fitness_class, days=1, **extra):
    payload = {
        "fitness_class_id": fitness_class.id,
        "booking_date": days_from_now(days).isoformat()
    }
    payload.update(extra)

    return client.post("/bookings", json=payload, headers=headers)


def test_student_can_create_a_booking(client, auth, make_user, make_class):
    student = make_user()
    fitness_class = make_class()

    response = book(client, auth(student), fitness_class)

    assert response.status_code == 201

    data = response.json()

    assert data["student_id"] == student.id
    assert data["fitness_class_id"] == fitness_class.id
    assert data["booking_date"] == days_from_now(1).isoformat()
    assert data["status"] == "pending"


def test_booking_needs_a_login(client, make_class):
    response = client.post(
        "/bookings",
        json={
            "fitness_class_id": make_class().id,
            "booking_date": days_from_now(1).isoformat()
        }
    )

    assert response.status_code == 401


def test_booking_error_responses(client, auth, make_user, make_class):
    student = make_user()
    fitness_class = make_class(capacity=1)

    assert book(client, auth(student), fitness_class).status_code == 201

    duplicate = book(client, auth(student), fitness_class)
    full = book(client, auth(make_user()), fitness_class)
    past = book(client, auth(student), fitness_class, days=-1)

    class MissingClass:
        id = 9999

    missing = book(client, auth(student), MissingClass)

    assert duplicate.status_code == 409
    assert full.status_code == 409
    assert past.status_code == 400
    assert missing.status_code == 404


def test_student_cannot_book_for_another_student(
    client, auth, make_user, make_class
):
    student = make_user()
    other = make_user()

    response = book(
        client, auth(student), make_class(), student_id=other.id
    )

    assert response.status_code == 403


def test_admin_can_book_for_a_student(client, auth, make_user, make_class):
    admin = make_user(UserRole.ADMIN)
    student = make_user()

    response = book(
        client, auth(admin), make_class(), student_id=student.id
    )

    assert response.status_code == 201
    assert response.json()["student_id"] == student.id


def test_each_role_lists_the_right_bookings(
    client, auth, make_user, make_class, make_booking
):
    admin = make_user(UserRole.ADMIN)
    coach = make_user(UserRole.INSTRUCTOR)
    first, second = make_user(), make_user()
    taught = make_class("Taught", instructor=coach)
    other = make_class("Other")

    make_booking(first, taught)
    make_booking(second, taught)
    make_booking(first, other)

    def count(user, **params):
        response = client.get("/bookings", params=params, headers=auth(user))
        assert response.status_code == 200
        return len(response.json())

    assert count(admin) == 3
    assert count(first) == 2
    assert count(second) == 1
    assert count(coach) == 2
    assert count(admin, status="pending") == 3
    assert count(admin, status="accepted") == 0


def test_invalid_status_filter_is_rejected(client, auth, make_user):
    response = client.get(
        "/bookings",
        params={"status": "nonsense"},
        headers=auth(make_user(UserRole.ADMIN))
    )

    assert response.status_code == 422


def test_who_can_read_a_booking(
    client, auth, make_user, make_class, make_booking
):
    admin = make_user(UserRole.ADMIN)
    owner = make_user()
    stranger = make_user()
    booking = make_booking(owner, make_class())
    url = f"/bookings/{booking.id}"

    assert client.get(url, headers=auth(owner)).status_code == 200
    assert client.get(url, headers=auth(admin)).status_code == 200
    assert client.get(url, headers=auth(stranger)).status_code == 403
    assert client.get("/bookings/9999", headers=auth(admin)).status_code == 404


def test_student_can_reschedule_a_booking(
    client, auth, make_user, make_class, make_booking
):
    student = make_user()
    booking = make_booking(student, make_class())

    response = client.patch(
        f"/bookings/{booking.id}",
        json={"booking_date": days_from_now(5).isoformat()},
        headers=auth(student)
    )

    assert response.status_code == 200
    assert response.json()["booking_date"] == days_from_now(5).isoformat()


def test_student_can_cancel_and_the_booking_is_kept(
    client, auth, make_user, make_class, make_booking
):
    student = make_user()
    booking = make_booking(student, make_class())

    response = client.post(f"/bookings/{booking.id}/cancel", headers=auth(student))

    assert response.status_code == 200
    assert response.json()["status"] == "cancelled"

    again = client.post(f"/bookings/{booking.id}/cancel", headers=auth(student))

    assert again.status_code == 409


def test_student_cannot_cancel_someone_elses_booking(
    client, auth, make_user, make_class, make_booking
):
    booking = make_booking(make_user(), make_class())

    response = client.post(
        f"/bookings/{booking.id}/cancel", headers=auth(make_user())
    )

    assert response.status_code == 403


def test_admin_can_accept_and_decline(
    client, auth, make_user, make_class, make_booking
):
    admin = make_user(UserRole.ADMIN)
    student = make_user()
    fitness_class = make_class()
    to_accept = make_booking(student, fitness_class, days_from_now(1))
    to_decline = make_booking(student, fitness_class, days_from_now(2))

    accepted = client.post(f"/bookings/{to_accept.id}/accept", headers=auth(admin))
    declined = client.post(f"/bookings/{to_decline.id}/decline", headers=auth(admin))

    assert accepted.status_code == 200
    assert accepted.json()["status"] == "accepted"
    assert declined.status_code == 200
    assert declined.json()["status"] == "declined"


def test_student_cannot_accept_or_decline(
    client, auth, make_user, make_class, make_booking
):
    student = make_user()
    booking = make_booking(student, make_class())

    accept = client.post(f"/bookings/{booking.id}/accept", headers=auth(student))
    decline = client.post(f"/bookings/{booking.id}/decline", headers=auth(student))
    current = client.get(f"/bookings/{booking.id}", headers=auth(student))

    assert accept.status_code == 403
    assert decline.status_code == 403
    assert current.json()["status"] == "pending"


def test_only_admin_can_delete_a_booking(
    client, auth, make_user, make_class, make_booking
):
    admin = make_user(UserRole.ADMIN)
    student = make_user()
    booking = make_booking(student, make_class())
    url = f"/bookings/{booking.id}"

    assert client.delete(url, headers=auth(student)).status_code == 403
    assert client.delete(url, headers=auth(admin)).status_code == 204
    assert client.get(url, headers=auth(admin)).status_code == 404
