# "Подай сигнал" in the header on every page, and the red "Обади се" button.
from conftest import make_staff

from flask_template.models import reports


def test_guest_sees_report_button_in_header(client):
    text = client.get("/reports/map").get_data(as_text=True)
    assert 'class="nav__report shimmer"' in text
    assert 'href="/reports/new"' in text


def test_staff_do_not_see_report_button(app, client):
    make_staff(app, client, "vik")
    assert 'class="nav__report shimmer"' not in client.get("/").get_data(as_text=True)


def test_urgent_form_has_call_button_for_chosen_service(client, resident):
    text = client.get("/reports/new?category=water").get_data(as_text=True)
    assert 'href="tel:+359889100948"' in text
    assert "Обади се" in text
    assert "112" in text


def test_inquiry_form_has_no_call_button(client, resident):
    text = client.get("/reports/new?kind=inquiry").get_data(as_text=True)
    assert "Обади се" not in text


def test_open_urgent_report_has_call_button(app, client, resident):
    with app.app_context():
        reports.create(resident, "power", "Няма ток", "бл. 5")
    text = client.get("/reports/1").get_data(as_text=True)
    assert 'href="tel:070016161"' in text


def test_resolved_or_inquiry_report_has_no_call_button(app, client, resident):
    with app.app_context():
        done = reports.create(resident, "power", "Няма ток", "бл. 5")
        reports.update_status(done, "resolved")
        reports.create(resident, "pothole", "Дупка", "ул. 1")
    assert "Обади се" not in client.get("/reports/1").get_data(as_text=True)
    assert "Обади се" not in client.get("/reports/2").get_data(as_text=True)
