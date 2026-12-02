from tests.conftest import PASSWORD


def register(client, **overrides):
    payload = {
        "name": "Sharon Lucy",
        "email": "sharon@gmail.com",
        "password": PASSWORD
    }
    payload.update(overrides)

    return client.post("/register", json=payload)


def test_register_creates_a_student_and_hides_the_password(client):
    response = register(client)

    assert response.status_code == 201

    data = response.json()

    assert data["name"] == "Sharon Lucy"
    assert data["email"] == "sharon@gmail.com"
    assert data["role"] == "student"
    assert "password" not in data
    assert "hashed_password" not in data


def test_register_cannot_be_used_to_become_an_admin(client):
    response = register(client, role="admin")

    assert response.status_code == 201
    assert response.json()["role"] == "student"


def test_register_rejects_duplicates_bad_emails_and_weak_passwords(client):
    assert register(client).status_code == 201
    assert register(client).status_code == 409
    assert register(client, email="not-an-email").status_code == 422
    assert register(client, email="b@gmail.com", password="1234").status_code == 422


def test_login_returns_a_token_that_opens_protected_routes(client):
    register(client)

    response = client.post(
        "/login",
        json={"email": "sharon@gmail.com", "password": PASSWORD}
    )

    assert response.status_code == 200

    data = response.json()

    assert data["token_type"] == "bearer"
    assert data["user"]["email"] == "sharon@gmail.com"

    me = client.get(
        "/users/me",
        headers={"Authorization": f"Bearer {data['access_token']}"}
    )

    assert me.status_code == 200
    assert me.json()["email"] == "sharon@gmail.com"


def test_login_with_wrong_credentials_is_unauthorized(client):
    register(client)

    wrong_password = client.post(
        "/login",
        json={"email": "sharon@gmail.com", "password": "WrongPassword1"}
    )
    unknown_email = client.post(
        "/login",
        json={"email": "nobody@gmail.com", "password": PASSWORD}
    )

    assert wrong_password.status_code == 401
    assert wrong_password.json()["detail"] == "Invalid email or password"
    assert wrong_password.headers["www-authenticate"] == "Bearer"
    assert unknown_email.status_code == 401
    assert unknown_email.json()["detail"] == "Invalid email or password"


def test_swagger_form_login_works(client):
    register(client)

    response = client.post(
        "/token",
        data={"username": "sharon@gmail.com", "password": PASSWORD}
    )

    assert response.status_code == 200
    assert response.json()["access_token"]


def test_logout(client):
    response = client.post("/logout")

    assert response.status_code == 200


def test_protected_routes_need_a_valid_token(client):
    assert client.get("/users/me").status_code == 401

    response = client.get(
        "/users/me",
        headers={"Authorization": "Bearer garbage"}
    )

    assert response.status_code == 401


def test_health_check(client):
    response = client.get("/health")

    assert response.status_code == 200
    assert response.json() == {"status": "ok"}
