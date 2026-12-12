import os
import tempfile

import pytest

from flask_template import create_app
from flask_template.db import init_db
from flask_template.models import users

PASSWORD = "secret123"

STAFF_PHONES = {
    "obshtina": "+359888000001",
    "vik": "+359888000002",
    "erp": "+359888000003",
    "chistota": "+359888000004",
}


@pytest.fixture
def app():
    db_fd, db_path = tempfile.mkstemp()
    upload_dir = tempfile.mkdtemp()
    app = create_app(
        {"TESTING": True, "DATABASE": db_path, "SECRET_KEY": "test"},
    )
    app.instance_path = upload_dir  # photos go to a temporary folder

    with app.app_context():
        init_db()

    yield app

    os.close(db_fd)
    os.unlink(db_path)


@pytest.fixture
def client(app):
    return app.test_client()


def login(client, who, password=PASSWORD):
    """Log in through the real login form with an email or a phone."""
    return client.post("/auth/login", data={"login": who, "password": password})


@pytest.fixture
def resident(app, client):
    """A logged-in resident. Returns their id."""
    with app.app_context():
        user_id = users.create(
            "Мария Иванова", "+359888100001", "maria@test.bg", PASSWORD
        )
    login(client, "maria@test.bg")
    return user_id


def make_staff(app, client, service):
    """Create a staff member of a service and log them in. Returns the login
    response."""
    with app.app_context():
        users.create_staff(
            "Служител Тестов",
            STAFF_PHONES[service],
            f"{service}@test.bg",
            PASSWORD,
            service,
        )
    return login(client, f"{service}@test.bg")
