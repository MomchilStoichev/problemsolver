from conftest import make_staff

from flask_template.models import reports, users


def add_reports(app):
    """One water report (ВиК) and one pothole (Община)."""
    with app.app_context():
        author = users.create("Мария", "maria@test.bg", "secret123")
        reports.create(author, "water", "Няма вода", "бл. 21")
        reports.create(author, "pothole", "Дупка", "ул. Калиакра")


def test_staff_page_needs_staff(client, resident):
    response = client.get("/staff/")
    assert response.headers["Location"] == "/"


def test_staff_page_needs_login(client):
    assert client.get("/staff/").headers["Location"].startswith("/auth/login")


def test_service_sees_only_its_reports(app, client):
    add_reports(app)
    make_staff(app, client, "vik")
    text = client.get("/staff/").get_data(as_text=True)
    assert "бл. 21" in text
    assert "ул. Калиакра" not in text


def test_municipality_sees_everything(app, client):
    add_reports(app)
    make_staff(app, client, "obshtina")
    text = client.get("/staff/?status=all").get_data(as_text=True)
    assert "бл. 21" in text
    assert "ул. Калиакра" in text


def test_set_status(app, client):
    add_reports(app)
    make_staff(app, client, "vik")
    response = client.post(
        "/staff/reports/1/status",
        data={"status": "accepted", "note": "Екипът е на място", "back": "/staff/"},
    )
    assert response.headers["Location"] == "/staff/"
    with app.app_context():
        report = reports.get_by_id(1)
    assert report["status"] == "accepted"
    assert report["staff_note"] == "Екипът е на място"


def test_set_status_rejects_bad_status(app, client):
    add_reports(app)
    make_staff(app, client, "vik")
    client.post("/staff/reports/1/status", data={"status": "deleted"})
    with app.app_context():
        assert reports.get_by_id(1)["status"] == "waiting"


def test_set_status_of_other_service_is_forbidden(app, client):
    add_reports(app)
    make_staff(app, client, "vik")
    response = client.post("/staff/reports/2/status", data={"status": "resolved"})
    assert response.status_code == 403


def test_set_status_ignores_outside_back_link(app, client):
    add_reports(app)
    make_staff(app, client, "vik")
    response = client.post(
        "/staff/reports/1/status",
        data={"status": "resolved", "back": "https://evil.com"},
    )
    assert response.headers["Location"] == "/staff/"


def test_resolved_filter(app, client):
    add_reports(app)
    make_staff(app, client, "obshtina")
    client.post("/staff/reports/1/status", data={"status": "resolved"})
    assert "бл. 21" not in client.get("/staff/").get_data(as_text=True)
    text = client.get("/staff/?status=resolved").get_data(as_text=True)
    assert "бл. 21" in text
