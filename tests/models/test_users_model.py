from flask_template.models import users


def test_create_and_get_by_email(app):
    with app.app_context():
        user_id = users.create("Мария", "Maria@Test.bg", "secret123")
        user = users.get_by_email("maria@test.bg")
    assert user["id"] == user_id
    assert user["role"] == "resident"
    assert user["email_verified"] == 0
    assert len(user["verify_code"]) == 6


def test_create_duplicate_email_returns_none(app):
    with app.app_context():
        users.create("Мария", "maria@test.bg", "secret123")
        assert users.create("Друга", "maria@test.bg", "secret456") is None


def test_password_is_not_stored_in_plain_text(app):
    with app.app_context():
        user_id = users.create("Мария", "maria@test.bg", "secret123")
        assert "secret123" not in users.get_by_id(user_id)["password_hash"]


def test_check_login(app):
    with app.app_context():
        users.create("Мария", "maria@test.bg", "secret123")
        assert users.check_login("maria@test.bg", "secret123") is not None
        assert users.check_login("maria@test.bg", "wrong") is None
        assert users.check_login("nobody@test.bg", "secret123") is None


def test_confirm_email_with_right_code(app):
    with app.app_context():
        user_id = users.create("Мария", "maria@test.bg", "secret123")
        code = users.get_by_id(user_id)["verify_code"]
        assert users.confirm_email(user_id, code)
        assert users.get_by_id(user_id)["email_verified"] == 1


def test_confirm_email_with_wrong_code(app):
    with app.app_context():
        user_id = users.create("Мария", "maria@test.bg", "secret123")
        assert not users.confirm_email(user_id, "000000x")
        assert not users.confirm_email(user_id, "")
        assert users.get_by_id(user_id)["email_verified"] == 0


def test_reset_code_changes_the_code(app):
    with app.app_context():
        user_id = users.create("Мария", "maria@test.bg", "secret123")
        code = users.reset_code(user_id)
        assert users.get_by_id(user_id)["verify_code"] == code


def test_create_staff_is_verified(app):
    with app.app_context():
        user_id = users.create_staff("Галя", "vik@test.bg", "secret123", "vik")
        user = users.get_by_id(user_id)
    assert user["role"] == "staff"
    assert user["service"] == "vik"
    assert user["email_verified"] == 1


def test_get_by_id_missing(app):
    with app.app_context():
        assert users.get_by_id(999) is None
