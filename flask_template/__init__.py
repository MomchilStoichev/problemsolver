import os

from flask import Flask


def create_app(test_config=None):
    """Create and configure the app (the application factory)."""
    app = Flask(__name__, instance_relative_config=True)
    app.config.from_mapping(
        SECRET_KEY="dev",
        DATABASE=os.path.join(app.instance_path, "flask_template.sqlite"),
        # Photos bigger than this are refused (10 MB).
        MAX_CONTENT_LENGTH=10 * 1024 * 1024,
        # Demo mode: show the email code on screen. Set to False in
        # instance/config.py once a real mail server (MAIL_HOST...) is set up.
        SHOW_CODES=True,
    )

    if test_config is None:
        app.config.from_pyfile("config.py", silent=True)
    else:
        app.config.from_mapping(test_config)

    os.makedirs(app.instance_path, exist_ok=True)

    from . import db

    db.init_app(app)

    from . import seed

    seed.init_app(app)

    from .controllers import register_controllers

    register_controllers(app)

    return app
