from flask_template.models import reports, users, votes


def test_add_once_per_person(app):
    with app.app_context():
        user_id = users.create("Мария", "+359888200001", "maria@test.bg", "secret123")
        report_id = reports.create(user_id, "water", "А", "1")
        assert votes.add(report_id, user_id)
        assert not votes.add(report_id, user_id)
        assert votes.count(report_id) == 1
        assert votes.has_voted(report_id, user_id)


def test_has_voted_false_at_start(app):
    with app.app_context():
        user_id = users.create("Мария", "+359888200001", "maria@test.bg", "secret123")
        report_id = reports.create(user_id, "water", "А", "1")
        assert not votes.has_voted(report_id, user_id)
        assert votes.count(report_id) == 0
