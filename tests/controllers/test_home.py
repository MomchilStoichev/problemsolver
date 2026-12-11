from flask_template.models import reports


def test_index_empty(client):
    text = client.get("/").get_data(as_text=True)
    assert "Кажи го" in text
    assert "Още няма сигнали" in text


def test_index_shows_latest_reports(app, client, resident):
    with app.app_context():
        reports.create(resident, "water", "Няма вода", "бл. 21")
    text = client.get("/").get_data(as_text=True)
    assert "бл. 21" in text
    assert "Засягат най-много хора" in text
