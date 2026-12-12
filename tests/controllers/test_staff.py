from conftest import make_staff

from flask_template.models import reports, users


def add_reports(app):
    """One water report (ВиК) and one pothole (Община)."""
    with app.app_context():
        author = users.create("Мария", "+359888200001", "maria@test.bg", "secret123")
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


# QA ISSUE-004: average days showed "9.1" instead of the Bulgarian "9,1".
def test_average_days_use_decimal_comma(app, client):
    add_reports(app)
    make_staff(app, client, "vik")
    client.post("/staff/reports/1/status", data={"status": "resolved"})
    text = client.get("/staff/").get_data(as_text=True)
    assert "0,0</span>" in text


# Live test: ERP staff saw the status form on a ВиК report (the save was refused).
def test_status_form_only_for_own_service(app, client):
    add_reports(app)
    make_staff(app, client, "erp")
    assert "Бележка към гражданина" not in client.get("/reports/1").get_data(
        as_text=True
    )


def test_status_form_for_own_service(app, client):
    add_reports(app)
    make_staff(app, client, "vik")
    assert "Бележка към гражданина" in client.get("/reports/1").get_data(as_text=True)


# Live test: staff could press "И мен ме засяга" and push reports up.
def test_staff_cannot_vote(app, client):
    add_reports(app)
    make_staff(app, client, "obshtina")
    assert "И мен ме засяга" not in client.get("/reports/1").get_data(as_text=True)
    client.post("/reports/1/vote")
    with app.app_context():
        assert reports.get_by_id(1)["votes"] == 0
