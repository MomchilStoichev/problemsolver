from conftest import PASSWORD, login

from flask_template.models import users


def test_register_page(client):
    assert "Нов профил" in client.get("/auth/register").get_data(as_text=True)


def test_register_creates_account_and_shows_demo_code(app, client):
    response = client.post(
        "/auth/register",
        data={"name": "Мария", "email": "maria@test.bg", "password": PASSWORD},
        follow_redirects=True,
    )
    text = response.get_data(as_text=True)
    assert "Потвърдете имейла си" in text
    with app.app_context():
        user = users.get_by_email("maria@test.bg")
    assert user is not None
    assert f"вашият код е {user['verify_code']}" in text


def test_register_rejects_bad_email(app, client):
    response = client.post(
        "/auth/register",
        data={"name": "Мария", "email": "not-an-email", "password": PASSWORD},
        follow_redirects=True,
    )
    assert "истински имейл" in response.get_data(as_text=True)
    with app.app_context():
        assert users.get_by_email("not-an-email") is None


def test_register_rejects_short_password(client):
    response = client.post(
        "/auth/register",
        data={"name": "Мария", "email": "maria@test.bg", "password": "123"},
        follow_redirects=True,
    )
    assert "поне 8 знака" in response.get_data(as_text=True)


def test_register_existing_email(client, resident):
    response = client.post(
        "/auth/register",
        data={"name": "Друга", "email": "maria@test.bg", "password": PASSWORD},
        follow_redirects=True,
    )
    assert "Вече има профил" in response.get_data(as_text=True)


def test_login_and_logout(client, resident):
    assert "Изход" in client.get("/").get_data(as_text=True)
    response = client.post("/auth/logout", follow_redirects=True)
    assert "Излязохте" in response.get_data(as_text=True)
    assert "Вход" in client.get("/").get_data(as_text=True)


def test_login_wrong_password(app, client):
    with app.app_context():
        users.create("Мария", "maria@test.bg", PASSWORD)
    response = client.post(
        "/auth/login",
        data={"email": "maria@test.bg", "password": "wrong"},
        follow_redirects=True,
    )
    assert "Грешен имейл или парола" in response.get_data(as_text=True)


def test_login_goes_back_to_next_page(app, client):
    with app.app_context():
        users.create("Мария", "maria@test.bg", PASSWORD)
    response = client.post(
        "/auth/login",
        data={"email": "maria@test.bg", "password": PASSWORD, "next": "/reports/"},
    )
    assert response.headers["Location"] == "/reports/"


def test_login_ignores_outside_next(app, client):
    with app.app_context():
        users.create("Мария", "maria@test.bg", PASSWORD)
    response = client.post(
        "/auth/login",
        data={"email": "maria@test.bg", "password": PASSWORD, "next": "//evil.com"},
    )
    assert response.headers["Location"] == "/"


def test_verify_with_right_code(app, client, unverified):
    with app.app_context():
        code = users.get_by_id(unverified)["verify_code"]
    response = client.post("/auth/verify", data={"code": code})
    assert response.headers["Location"] == "/reports/new"
    with app.app_context():
        assert users.get_by_id(unverified)["email_verified"] == 1


def test_verify_with_wrong_code(app, client, unverified):
    response = client.post("/auth/verify", data={"code": "abc"}, follow_redirects=True)
    assert "Кодът не е верен" in response.get_data(as_text=True)


def test_verify_needs_login(client):
    response = client.get("/auth/verify")
    assert response.headers["Location"].startswith("/auth/login")


def test_resend_gives_new_code(app, client, unverified):
    response = client.post("/auth/verify/resend", follow_redirects=True)
    assert "Изпратихме нов код" in response.get_data(as_text=True)


def test_unverified_cannot_report(client, unverified):
    response = client.get("/reports/new")
    assert response.headers["Location"] == "/auth/verify"


def test_staff_login_goes_to_staff_page(app, client):
    with app.app_context():
        users.create_staff("Галя", "vik@test.bg", PASSWORD, "vik")
    response = login(client, "vik@test.bg")
    assert response.headers["Location"] == "/staff/"


# QA ISSUE-003: after login the guest returns to the form they asked for.
def test_login_returns_to_next_with_query(app, client):
    with app.app_context():
        users.create("Мария", "maria@test.bg", PASSWORD)
    response = client.post(
        "/auth/login",
        data={
            "email": "maria@test.bg",
            "password": PASSWORD,
            "next": "/reports/new?category=power",
        },
    )
    assert response.headers["Location"] == "/reports/new?category=power"


# Live test: after a refused registration the name and email were wiped.
def test_register_keeps_name_and_email_after_error(client):
    client.post(
        "/auth/register",
        data={"name": "Мария", "email": "maria@test.bg", "password": "123"},
    )
    text = client.get("/auth/register").get_data(as_text=True)
    assert 'value="Мария"' in text
    assert 'value="maria@test.bg"' in text
