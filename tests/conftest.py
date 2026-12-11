import os
import tempfile

import pytest

from flask_template import create_app
from flask_template.db import init_db
from flask_template.models import users

PASSWORD = "secret123"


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


def login(client, email, password=PASSWORD):
    """Log in through the real login form."""
    return client.post("/auth/login", data={"email": email, "password": password})


@pytest.fixture
def resident(app, client):
    """A logged-in resident with a confirmed email. Returns their id."""
    with app.app_context():
        user_id = users.create("Мария", "maria@test.bg", PASSWORD)
        users.confirm_email(user_id, users.get_by_id(user_id)["verify_code"])
    login(client, "maria@test.bg")
    return user_id


@pytest.fixture
def unverified(app, client):
    """A logged-in resident who has not confirmed their email yet. Returns their id."""
    with app.app_context():
        user_id = users.create("Петър", "petar@test.bg", PASSWORD)
    login(client, "petar@test.bg")
    return user_id


def make_staff(app, client, service):
    """Create a staff member of a service and log them in. Returns their id."""
    with app.app_context():
        email = f"{service}@test.bg"
        user_id = users.create_staff("Служител", email, PASSWORD, service)
    login(client, f"{service}@test.bg")
    return user_id
