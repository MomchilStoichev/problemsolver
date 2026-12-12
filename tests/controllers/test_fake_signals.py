# Protection against fake and spam signals.
from conftest import make_staff

from flask_template.db import get_db
from flask_template.models import reports, users


def form(**extra):
    data = {
        "category": "water",
        "address": "бл. 21",
        "description": "Няма вода от сутринта",
        "lat": "43.5752",
        "lng": "27.8118",
    }
    data.update(extra)
    return data


def make_old(app, hours):
    """Pretend every report was made `hours` ago."""
    with app.app_context():
        db = get_db()
        db.execute(
            "UPDATE reports SET created_at = datetime('now', ?)", (f"-{hours} hours",)
        )
        db.commit()


def count(app):
    with app.app_context():
        return len(reports.get_all(include_rejected=True))


def test_two_minutes_between_reports(app, client, resident):
    client.post("/reports/new", data=form())
    response = client.post(
        "/reports/new", data=form(category="trash", lat="43.56"), follow_redirects=True
    )
    assert "Изчакайте" in response.get_data(as_text=True)
    assert count(app) == 1


def test_at_most_five_reports_a_day(app, client, resident):
    for i in range(5):
        client.post("/reports/new", data=form(lat=f"43.5{i}"))
        make_old(app, 1)
    response = client.post(
        "/reports/new", data=form(lat="43.59"), follow_redirects=True
    )
    assert "най-много 5 сигнала на ден" in response.get_data(as_text=True)
    assert count(app) == 5


def test_same_problem_nearby_points_to_the_existing_report(app, client, resident):
    with app.app_context():
        other = users.create("Петър Колев", "+359888200002", "petar@test.bg", "x" * 8)
        reports.create(other, "water", "Няма вода", "бл. 20", lat=43.5752, lng=27.8120)
    response = client.post("/reports/new", data=form(), follow_redirects=True)
    text = response.get_data(as_text=True)
    assert "Вече има такъв сигнал наблизо" in text
    assert 'href="/reports/1"' in text
    assert count(app) == 1


def test_same_problem_far_away_or_old_is_allowed(app, client, resident):
    with app.app_context():
        other = users.create("Петър Колев", "+359888200002", "petar@test.bg", "x" * 8)
        reports.create(other, "water", "Далеч", "Рилци", lat=43.5985, lng=27.8318)
    client.post("/reports/new", data=form())
    assert count(app) == 2


def test_bots_filling_the_hidden_field_are_refused(app, client, resident):
    client.post("/reports/new", data=form(website="http://spam.example"))
    assert count(app) == 0


def test_staff_can_reject_a_fake_report_and_it_disappears(app, client, resident):
    client.post("/reports/new", data=form(description="Фалшив сигнал"))
    client.post("/auth/logout")
    make_staff(app, client, "vik")
    client.post("/staff/reports/1/status", data={"status": "rejected"})
    client.post("/auth/logout")
    assert "Фалшив сигнал" not in client.get("/reports/").get_data(as_text=True)
    assert client.get("/reports/points.json").get_json() == []
    assert "Отхвърлен" in client.get("/reports/1").get_data(as_text=True)


def test_rejected_reports_are_not_counted_on_home(app, client, resident):
    client.post("/reports/new", data=form())
    with app.app_context():
        reports.update_status(1, "rejected")
        assert reports.count_by_status()["total"] == 0


def test_three_rejected_reports_block_new_ones(app, client, resident):
    with app.app_context():
        for i in range(3):
            reports.update_status(
                reports.create(resident, "trash", "Фалшив", f"бл. {i}"), "rejected"
            )
    make_old(app, 30)
    response = client.post("/reports/new", data=form(), follow_redirects=True)
    assert "не може да подава нови сигнали" in response.get_data(as_text=True)
    assert count(app) == 3


def test_staff_page_has_rejected_tab(app, client):
    make_staff(app, client, "obshtina")
    assert "status=rejected" in client.get("/staff/").get_data(as_text=True)
