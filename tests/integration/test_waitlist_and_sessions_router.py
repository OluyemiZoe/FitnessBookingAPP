from models.enums import UserRole
from tests.helpers import days_from_now


def book(client, headers, fitness_class, days=2):
    return client.post(
        "/bookings",
        json={"fitness_class_id": fitness_class.id, "booking_date": days_from_now(days).isoformat()},
        headers=headers
    )


def join(client, headers, fitness_class, days=2):
    return client.post(
        "/waitlist",
        json={"fitness_class_id": fitness_class.id, "booking_date": days_from_now(days).isoformat()},
        headers=headers
    )


def test_waitlist_flow(client, auth, make_user, make_class):
    holder, waiting = make_user(), make_user()
    full = make_class("Full", capacity=1)
    held = book(client, auth(holder), full)

    joined = join(client, auth(waiting), full)
    mine = client.get("/waitlist/me", headers=auth(waiting))

    assert joined.status_code == 201
    assert joined.json()["position"] == 1
    assert len(mine.json()) == 1

    client.post(f"/bookings/{held.json()['id']}/cancel", headers=auth(holder))

    assert client.get("/waitlist/me", headers=auth(waiting)).json() == []

    bookings = client.get("/bookings", headers=auth(waiting)).json()

    assert len(bookings) == 1
    assert bookings[0]["fitness_class_id"] == full.id


def test_waitlist_rules(client, auth, make_user, make_class):
    student = make_user()
    roomy = make_class("Roomy", capacity=5)
    full = make_class("Full", capacity=1)
    book(client, auth(make_user()), full)

    assert join(client, auth(student), roomy).status_code == 400
    assert join(client, auth(student), full).status_code == 201
    assert join(client, auth(student), full).status_code == 409
    assert join(client, {}, full).status_code == 401


def test_leaving_the_waitlist(client, auth, make_user, make_class):
    waiting, other = make_user(), make_user()
    full = make_class("Full", capacity=1)
    book(client, auth(make_user()), full)
    entry_id = join(client, auth(waiting), full).json()["id"]

    assert client.delete(f"/waitlist/{entry_id}", headers=auth(other)).status_code == 404
    assert client.delete(f"/waitlist/{entry_id}", headers=auth(waiting)).status_code == 204


def test_class_weekdays_are_saved_and_returned(client, auth, make_user):
    admin = make_user(UserRole.ADMIN)

    created = client.post(
        "/classes",
        json={"title": "Weekday Yoga", "capacity": 10, "days_of_week": [0, 2, 4]},
        headers=auth(admin)
    )
    invalid = client.post(
        "/classes",
        json={"title": "Bad", "capacity": 10, "days_of_week": [0, 9]},
        headers=auth(admin)
    )

    assert created.status_code == 201
    assert created.json()["days_of_week"] == [0, 2, 4]
    assert invalid.status_code == 422


def test_a_session_can_be_cancelled(client, auth, make_user, make_class, notifier):
    admin = make_user(UserRole.ADMIN)
    student = make_user()
    daily = make_class("Daily")
    book(client, auth(student), daily)
    day = days_from_now(2).isoformat()

    denied = client.post(
        f"/classes/{daily.id}/cancellations", json={"session_date": day}, headers=auth(student)
    )
    cancelled = client.post(
        f"/classes/{daily.id}/cancellations",
        json={"session_date": day, "reason": "Public holiday"},
        headers=auth(admin)
    )
    listing = client.get(f"/classes/{daily.id}/cancellations")
    rebook = book(client, auth(make_user()), daily)

    assert denied.status_code == 403
    assert cancelled.status_code == 201
    assert [c["reason"] for c in listing.json()] == ["Public holiday"]
    assert rebook.status_code == 409
    assert "Class cancelled: Daily" in notifier.subjects(student.email)
    assert client.get("/bookings", headers=auth(student)).json()[0]["status"] == "cancelled"
