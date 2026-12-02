from datetime import date, timedelta

TODAY = date.today().isoformat()
YESTERDAY = (date.today() - timedelta(days=1)).isoformat()


def connect(client, headers, name="My phone"):
    return client.post("/devices", json={"name": name, "kind": "phone"}, headers=headers)


def test_connecting_a_device_shows_the_token_only_once(client, auth, make_user):
    student = make_user()

    created = connect(client, auth(student))
    listing = client.get("/devices", headers=auth(student))

    assert created.status_code == 201
    assert created.json()["token"].startswith("fb_")
    assert len(listing.json()) == 1
    assert "token" not in listing.json()[0]


def test_a_device_can_sync_and_the_user_sees_the_history(client, auth, make_user):
    student = make_user()
    token = connect(client, auth(student)).json()["token"]

    sync = client.post(
        "/sync/activity",
        json={"records": [
            {"record_date": YESTERDAY, "steps": 8000, "calories": 400},
            {"record_date": TODAY, "steps": 2500, "avg_heart_rate": 72}
        ]},
        headers={"X-Device-Token": token}
    )
    history = client.get("/activity", headers=auth(student))

    assert sync.status_code == 200
    assert sync.json() == {"synced": 2}
    assert [r["steps"] for r in history.json()] == [8000, 2500]
    assert history.json()[0]["source"] == "device"


def test_sync_needs_a_valid_device_token(client):
    response = client.post(
        "/sync/activity",
        json={"records": [{"record_date": TODAY, "steps": 10}]},
        headers={"X-Device-Token": "fb_wrong"}
    )

    assert response.status_code == 401


def test_sync_rejects_impossible_values(client, auth, make_user):
    token = connect(client, auth(make_user())).json()["token"]

    response = client.post(
        "/sync/activity",
        json={"records": [{"record_date": TODAY, "steps": -1}]},
        headers={"X-Device-Token": token}
    )

    assert response.status_code == 422


def test_users_only_see_their_own_data(client, auth, make_user):
    first, second = make_user(), make_user()
    client.put(f"/activity/{TODAY}", json={"steps": 5000}, headers=auth(first))

    assert len(client.get("/activity", headers=auth(first)).json()) == 1
    assert client.get("/activity", headers=auth(second)).json() == []


def test_manual_logging_and_delete(client, auth, make_user):
    student = make_user()

    logged = client.put(f"/activity/{TODAY}", json={"steps": 5000, "active_minutes": 40}, headers=auth(student))
    removed = client.delete(f"/activity/{logged.json()['id']}", headers=auth(student))

    assert logged.status_code == 200
    assert logged.json()["source"] == "manual"
    assert removed.status_code == 204
    assert client.get("/activity", headers=auth(student)).json() == []


def test_disconnecting_a_device(client, auth, make_user):
    student = make_user()
    other = make_user()
    device_id = connect(client, auth(student)).json()["id"]

    assert client.delete(f"/devices/{device_id}", headers=auth(other)).status_code == 404
    assert client.delete(f"/devices/{device_id}", headers=auth(student)).status_code == 204
