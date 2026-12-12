from flask_template.models import reports, users


def test_seed_db_adds_sample_data(app):
    result = app.test_cli_runner().invoke(args=["seed-db"])
    assert "Added sample data" in result.output
    with app.app_context():
        assert len(reports.get_all()) >= 10
        assert users.get_by_phone("+359888000001")["role"] == "staff"
        assert users.check_login("maria@example.com", "demo1234") is not None
