import io

PNG = b"\x89PNG\r\n\x1a\n" + b"\x00" * 64


def test_profile_needs_login(client):
    response = client.get("/profile/")
    assert response.status_code == 302


def test_profile_shows_my_data(client, resident):
    text = client.get("/profile/").get_data(as_text=True)
    assert "Моят профил" in text
    assert "maria@test.bg" in text
    assert "+359888100001" in text


def test_header_links_to_profile(client, resident):
    assert 'href="/profile/"' in client.get("/").get_data(as_text=True)


def test_change_profile_photo(client, resident):
    response = client.post(
        "/profile/photo",
        data={"photo": (io.BytesIO(PNG), "me.png")},
        content_type="multipart/form-data",
        follow_redirects=True,
    )
    assert "Профилната снимка е сменена" in response.get_data(as_text=True)
    picture = client.get("/profile/photo/1")
    assert picture.status_code == 200
    assert picture.data.startswith(b"\x89PNG")


def test_profile_photo_must_be_a_picture(client, resident):
    response = client.post(
        "/profile/photo",
        data={"photo": (io.BytesIO(b"not a picture"), "x.txt")},
        content_type="multipart/form-data",
        follow_redirects=True,
    )
    assert "Изберете снимка" in response.get_data(as_text=True)
    assert client.get("/profile/photo/1").status_code == 404
