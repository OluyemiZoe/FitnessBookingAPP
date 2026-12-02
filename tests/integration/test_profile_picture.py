JPEG = b"\xff\xd8\xff\xe0" + b"0" * 200


def upload(client, headers, content=JPEG, name="me.jpg", kind="image/jpeg"):
    return client.post(
        "/users/me/avatar",
        files={"file": (name, content, kind)},
        headers=headers
    )


def test_user_can_upload_a_profile_picture(client, auth, make_user):
    student = make_user()

    response = upload(client, auth(student))

    assert response.status_code == 200
    assert response.json()["avatar_url"].startswith("/media/avatars/")
    assert client.get("/users/me", headers=auth(student)).json()["avatar_url"] == response.json()["avatar_url"]


def test_only_real_images_are_accepted(client, auth, make_user):
    response = upload(client, auth(make_user()), b"not an image", "me.jpg")

    assert response.status_code == 400


def test_upload_needs_a_login(client):
    response = client.post(
        "/users/me/avatar",
        files={"file": ("me.jpg", JPEG, "image/jpeg")}
    )

    assert response.status_code == 401


def test_user_can_remove_their_picture(client, auth, make_user):
    student = make_user()
    upload(client, auth(student))

    response = client.delete("/users/me/avatar", headers=auth(student))

    assert response.status_code == 200
    assert response.json()["avatar_url"] is None
