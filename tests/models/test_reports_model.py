import pytest

from flask_template.models import reports, users, votes


@pytest.fixture
def author(app):
    with app.app_context():
        return users.create("Мария", "+359888200001", "maria@test.bg", "secret123")


def test_create_takes_kind_and_service_from_category(app, author):
    with app.app_context():
        report_id = reports.create(author, "water", "Няма вода", "бл. 5")
        report = reports.get_by_id(report_id)
    assert report["kind"] == "urgent"
    assert report["service"] == "vik"
    assert report["status"] == "waiting"
    assert report["author_name"] == "Мария"
    assert report["votes"] == 0


def test_create_unknown_category_returns_none(app, author):
    with app.app_context():
        assert reports.create(author, "aliens", "?", "?") is None


def test_get_by_id_missing(app):
    with app.app_context():
        assert reports.get_by_id(999) is None


def test_get_all_filters(app, author):
    with app.app_context():
        reports.create(author, "water", "Няма вода", "бл. 5", "Дружба")
        reports.create(author, "pothole", "Дупка", "ул. Калиакра", "Център")
        assert len(reports.get_all()) == 2
        assert len(reports.get_all({"kind": "urgent"})) == 1
        assert len(reports.get_all({"neighborhood": "Център"})) == 1
        assert len(reports.get_all({"category": "trash"})) == 0


def test_get_all_ignores_unknown_and_empty_filters(app, author):
    with app.app_context():
        reports.create(author, "water", "Няма вода", "бл. 5")
        assert len(reports.get_all({"evil": "x", "status": ""})) == 1


def test_get_all_by_votes(app, author):
    with app.app_context():
        first = reports.create(author, "water", "А", "1")
        second = reports.create(author, "water", "Б", "2")
        votes.add(second, author)
        rows = reports.get_all(order="votes")
    assert [row["id"] for row in rows] == [second, first]


def test_priority_puts_urgent_first(app, author):
    with app.app_context():
        reports.create(author, "pothole", "Дупка", "1")
        urgent = reports.create(author, "power", "Няма ток", "2")
        assert reports.get_all(order="priority")[0]["id"] == urgent


def test_get_by_user(app, author):
    with app.app_context():
        other = users.create("Петър", "+359888200002", "petar@test.bg", "secret123")
        reports.create(author, "water", "А", "1")
        reports.create(other, "water", "Б", "2")
        assert len(reports.get_by_user(author)) == 1


def test_update_status_and_counts(app, author):
    with app.app_context():
        report_id = reports.create(author, "water", "А", "1")
        reports.create(author, "trash", "Б", "2")
        reports.update_status(report_id, "resolved", "Оправено")
        assert reports.get_by_id(report_id)["staff_note"] == "Оправено"
        counts = reports.count_by_status()
        assert counts == {
            "waiting": 1,
            "accepted": 0,
            "resolved": 1,
            "rejected": 0,
            "total": 2,
        }
        assert reports.count_by_status("vik")["total"] == 1
        assert reports.average_days_to_resolve() is not None


def test_count_open_by(app, author):
    with app.app_context():
        reports.create(author, "water", "А", "1", "Дружба")
        reports.create(author, "water", "Б", "2", "Дружба")
        reports.create(author, "trash", "В", "3", "Център")
        assert reports.count_open_by("category")[0] == ("water", 2)
        assert reports.count_open_by("neighborhood", "chistota") == [("Център", 1)]
        assert reports.count_open_by("phone") == []


def test_average_days_without_resolved_is_none(app):
    with app.app_context():
        assert reports.average_days_to_resolve() is None


def test_map_points_only_with_coordinates(app, author):
    with app.app_context():
        reports.create(author, "water", "А", "1", lat=43.57, lng=27.83)
        reports.create(author, "water", "Б", "2")
        points = reports.map_points()
    assert len(points) == 1
    assert points[0]["label"] == "Няма вода / спукана тръба"
