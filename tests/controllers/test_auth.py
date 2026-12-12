from conftest import PASSWORD, login, make_staff

from flask_template.models import users

FORM = {
    "first_name": "Мария",
    "last_name": "Иванова",
    "phone": "0888 123 456",
    "email": "Maria@Test.bg",
    "password": PASSWORD,
    "password2": PASSWORD,
}


def register(client, **changes):
    return client.post(
        "/auth/register", data={**FORM, **changes}, follow_redirects=True
    )


def test_register_page_asks_for_everything(client):
    text = client.get("/auth/register").get_data(as_text=True)
    for field in ("first_name", "last_name", "phone", "email", "password", "password2"):
        assert f'name="{field}"' in text


def test_register_logs_in_straight_away(app, client):
    response = client.post("/auth/register", data=FORM)
    assert response.headers["Location"] == "/"
    with app.app_context():
        user = users.get_by_email("maria@test.bg")
    assert user["name"] == "Мария Иванова"
    assert user["phone"] == "+359888123456"
    assert "Изход" in client.get("/").get_data(as_text=True)


def test_every_field_is_required(app, client):
    for field in ("first_name", "last_name", "phone", "email", "password", "password2"):
        response = register(client, **{field: ""})
        assert "Попълнете всички полета" in response.get_data(as_text=True)
    with app.app_context():
        assert users.get_by_email("maria@test.bg") is None


def test_register_refuses_bad_phone(client):
    response = register(client, phone="12345")
    assert "мобилен номер" in response.get_data(as_text=True)


def test_register_refuses_bad_email(client):
    response = register(client, email="maria")
    assert "истински имейл" in response.get_data(as_text=True)


def test_register_refuses_short_password(client):
    response = register(client, password="123", password2="123")
    assert "поне 8 знака" in response.get_data(as_text=True)


def test_register_refuses_different_passwords(app, client):
    response = register(client, password2="secret999")
    assert "Паролите не съвпадат" in response.get_data(as_text=True)
    with app.app_context():
        assert users.get_by_email("maria@test.bg") is None


def test_register_keeps_typed_values_but_not_password(client):
    client.post("/auth/register", data={**FORM, "phone": "12345"})
    text = client.get("/auth/register").get_data(as_text=True)
    assert 'value="Мария"' in text
    assert 'value="Иванова"' in text
    assert 'value="Maria@Test.bg"' in text
    assert PASSWORD not in text


def test_register_existing_email_or_phone(client):
    register(client)
    client.post("/auth/logout")
    for change in ({"phone": "0888 999 999"}, {"email": "other@test.bg"}):
        response = register(client, **change)
        assert "Вече има профил с този имейл или телефон" in response.get_data(
            as_text=True
        )


def test_no_code_pages_anymore(client):
    for page in ("/auth/verify", "/auth/forgot", "/auth/reset"):
        assert client.get(page).status_code == 404
    assert "Забравена парола" not in client.get("/auth/login").get_data(as_text=True)


def test_login_with_email_or_phone_and_password(client, resident):
    client.post("/auth/logout")
    assert login(client, "Maria@Test.bg").headers["Location"] == "/"
    client.post("/auth/logout")
    assert login(client, "0888 100 001").headers["Location"] == "/"


def test_login_wrong_password(client, resident):
    client.post("/auth/logout")
    response = client.post(
        "/auth/login",
        data={"login": "maria@test.bg", "password": "wrong"},
        follow_redirects=True,
    )
    assert "Грешен имейл, телефон или парола" in response.get_data(as_text=True)


def test_login_returns_to_next_page(client, resident):
    client.post("/auth/logout")
    client.get("/reports/new?category=power")  # remembers where the guest wanted to go
    response = login(client, "maria@test.bg")
    assert response.headers["Location"] == "/reports/new?category=power"


def test_login_ignores_outside_next(client, resident):
    client.post("/auth/logout")
    client.get("/auth/login?next=//evil.com")
    assert login(client, "maria@test.bg").headers["Location"] == "/"


def test_staff_login_goes_to_staff_page(app, client):
    assert make_staff(app, client, "vik").headers["Location"] == "/staff/"


def test_logout(client, resident):
    response = client.post("/auth/logout", follow_redirects=True)
    assert "Излязохте" in response.get_data(as_text=True)
    assert "Вход" in client.get("/").get_data(as_text=True)
