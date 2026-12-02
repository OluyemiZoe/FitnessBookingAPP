from models.enums import UserRole
from tests.helpers import days_from_now


def test_admin_can_create_a_class(client, auth, make_user):
    admin = make_user(UserRole.ADMIN)

    response = client.post(
        "/classes",
        json={"title": "Morning Yoga", "capacity": 30},
        headers=auth(admin)
    )

    assert response.status_code == 201

    data = response.json()

    assert data["title"] == "Morning Yoga"
    assert data["capacity"] == 30
    assert data["instructor_id"] is None


def test_creating_a_class_needs_an_admin(client, auth, make_user):
    payload = {"title": "Yoga", "capacity": 10}

    assert client.post("/classes", json=payload).status_code == 401
    assert client.post(
        "/classes", json=payload, headers=auth(make_user())
    ).status_code == 403


def test_invalid_class_data_is_rejected(client, auth, make_user):
    admin = make_user(UserRole.ADMIN)

    zero = client.post(
        "/classes", json={"title": "Yoga", "capacity": 0}, headers=auth(admin)
    )
    blank = client.post(
        "/classes", json={"title": "  ", "capacity": 5}, headers=auth(admin)
    )

    assert zero.status_code == 422
    assert blank.status_code == 422


def test_classes_can_be_browsed_without_logging_in(client, make_class):
    first = make_class("Yoga")
    make_class("Pilates")

    listing = client.get("/classes")
    single = client.get(f"/classes/{first.id}")

    assert listing.status_code == 200
    assert len(listing.json()) == 2
    assert single.json()["title"] == "Yoga"
    assert client.get("/classes/9999").status_code == 404


def test_admin_can_update_a_class(client, auth, make_user, make_class):
    admin = make_user(UserRole.ADMIN)
    fitness_class = make_class("Morning Yoga", capacity=30)

    response = client.put(
        f"/classes/{fitness_class.id}",
        json={"title": "Evening Yoga", "capacity": 40},
        headers=auth(admin)
    )

    assert response.status_code == 200
    assert response.json()["title"] == "Evening Yoga"
    assert response.json()["capacity"] == 40


def test_admin_can_assign_and_unassign_an_instructor(
    client, auth, make_user, make_class
):
    admin = make_user(UserRole.ADMIN)
    coach = make_user(UserRole.INSTRUCTOR)
    fitness_class = make_class()
    url = f"/classes/{fitness_class.id}/instructor"

    assigned = client.put(url, json={"instructor_id": coach.id}, headers=auth(admin))
    unassigned = client.put(url, json={"instructor_id": None}, headers=auth(admin))

    assert assigned.json()["instructor_id"] == coach.id
    assert unassigned.json()["instructor_id"] is None


def test_assignment_rules(client, auth, make_user, make_class):
    admin = make_user(UserRole.ADMIN)
    student = make_user()
    url = f"/classes/{make_class().id}/instructor"

    assert client.put(
        url, json={"instructor_id": student.id}, headers=auth(admin)
    ).status_code == 400
    assert client.put(
        url, json={"instructor_id": 9999}, headers=auth(admin)
    ).status_code == 404
    assert client.put(
        url, json={"instructor_id": None}, headers=auth(student)
    ).status_code == 403


def test_instructor_can_view_assigned_classes(
    client, make_user, make_class
):
    coach = make_user(UserRole.INSTRUCTOR)
    other = make_user(UserRole.INSTRUCTOR)
    make_class("Yoga", instructor=coach)
    make_class("Pilates", instructor=coach)
    make_class("Spin", instructor=other)

    response = client.get(f"/classes/instructor/{coach.id}")

    assert response.status_code == 200
    assert len(response.json()) == 2
    assert all(c["instructor_id"] == coach.id for c in response.json())


def test_delete_class(client, auth, make_user, make_class):
    admin = make_user(UserRole.ADMIN)
    student = make_user()
    fitness_class = make_class()

    assert client.delete(
        f"/classes/{fitness_class.id}", headers=auth(student)
    ).status_code == 403
    assert client.delete(
        f"/classes/{fitness_class.id}", headers=auth(admin)
    ).status_code == 204
    assert client.get(f"/classes/{fitness_class.id}").status_code == 404


def test_class_with_bookings_cannot_be_deleted(
    client, auth, make_user, make_class, make_booking
):
    admin = make_user(UserRole.ADMIN)
    fitness_class = make_class()
    make_booking(make_user(), fitness_class)

    response = client.delete(f"/classes/{fitness_class.id}", headers=auth(admin))

    assert response.status_code == 409


def test_availability(client, make_user, make_class, make_booking):
    fitness_class = make_class(capacity=3)
    day = days_from_now(1)
    make_booking(make_user(), fitness_class, day)

    response = client.get(
        f"/classes/{fitness_class.id}/availability",
        params={"booking_date": day.isoformat()}
    )

    assert response.status_code == 200
    assert response.json()["capacity"] == 3
    assert response.json()["booked"] == 1
    assert response.json()["available"] == 2


def test_class_times_are_saved_and_returned(client, auth, make_user):
    admin = make_user(UserRole.ADMIN)

    response = client.post(
        "/classes",
        json={"title": "Evening Yoga", "capacity": 12, "start_time": "18:00", "end_time": "19:00"},
        headers=auth(admin)
    )

    assert response.status_code == 201
    assert response.json()["start_time"] == "18:00:00"
    assert response.json()["end_time"] == "19:00:00"

    backwards = client.post(
        "/classes",
        json={"title": "Odd", "capacity": 5, "start_time": "19:00", "end_time": "18:00"},
        headers=auth(admin)
    )

    assert backwards.status_code == 400


def test_next_availability_lists_every_class(client, make_user, make_class, make_booking):
    first = make_class("Yoga", capacity=3)
    make_class("Pilates", capacity=5)
    make_booking(make_user(), first, days_from_now(0))

    response = client.get("/classes/next-availability")

    assert response.status_code == 200

    data = {item["fitness_class_id"]: item for item in response.json()}

    assert len(data) == 2
    assert data[first.id]["available"] == 2
    assert data[first.id]["session_date"] == days_from_now(0).isoformat()
