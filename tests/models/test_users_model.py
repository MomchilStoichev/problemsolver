import pytest

from flask_template.models import users

PHONE = "+359888123456"
EMAIL = "maria@test.bg"
PASSWORD = "secret123"


def make(app):
    with app.app_context():
        return users.create("Мария Иванова", PHONE, EMAIL, PASSWORD)


@pytest.mark.parametrize(
    "typed",
    ["0888123456", "088 812 3456", "+359888123456", "359 888 123 456", "0888-123-456"],
)
def test_normalize_phone_accepts_bulgarian_mobiles(typed):
    assert users.normalize_phone(typed) == PHONE


@pytest.mark.parametrize("typed", ["", "123", "0581234567", "+44 7700 900123", "абв"])
def test_normalize_phone_refuses_other_numbers(typed):
    assert users.normalize_phone(typed) is None


@pytest.mark.parametrize("typed", ["Maria@Test.bg ", "maria@test.bg"])
def test_normalize_email(typed):
    assert users.normalize_email(typed) == EMAIL


@pytest.mark.parametrize("typed", ["", "maria", "maria@", "@test.bg", "ma ria@test.bg"])
def test_normalize_email_refuses_bad(typed):
    assert users.normalize_email(typed) is None


def test_create_and_find_by_phone_or_email(app):
    user_id = make(app)
    with app.app_context():
        assert users.get_by_phone(PHONE)["id"] == user_id
        user = users.get_by_email(EMAIL)
    assert user["name"] == "Мария Иванова"
    assert user["role"] == "resident"
    assert PASSWORD not in user["password_hash"]


def test_duplicate_phone_or_email_returns_none(app):
    make(app)
    with app.app_context():
        assert users.create("Друга", PHONE, "other@test.bg", PASSWORD) is None
        assert users.create("Друга", "+359888999999", EMAIL, PASSWORD) is None


def test_check_login_with_email_or_phone(app):
    make(app)
    with app.app_context():
        assert users.check_login("Maria@Test.bg", PASSWORD) is not None
        assert users.check_login("0888 123 456", PASSWORD) is not None
        assert users.check_login(EMAIL, "wrong") is None
        assert users.check_login("nobody@test.bg", PASSWORD) is None


def test_create_staff(app):
    with app.app_context():
        user_id = users.create_staff(
            "Галя Петрова", "+359888000002", "vik@test.bg", PASSWORD, "vik"
        )
        user = users.get_by_id(user_id)
    assert user["role"] == "staff"
    assert user["service"] == "vik"


def test_get_by_id_missing(app):
    with app.app_context():
        assert users.get_by_id(999) is None
