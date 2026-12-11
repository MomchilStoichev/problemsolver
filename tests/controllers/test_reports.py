import io

from flask_template.models import reports, votes

# The smallest valid PNG picture (1x1 pixel).
PNG = (
    b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR\x00\x00\x00\x01\x00\x00\x00\x01\x08\x06"
    b"\x00\x00\x00\x1f\x15\xc4\x89\x00\x00\x00\rIDATx\x9cc\xf8\x0f\x00\x00\x01\x01"
    b"\x00\x05\x18\xd8N\x00\x00\x00\x00IEND\xaeB`\x82"
)


def form(**extra):
    data = {
        "category": "water",
        "address": "бл. 21",
        "neighborhood": "Добротица",
        "description": "Няма вода от сутринта",
        "lat": "43.5752",
        "lng": "27.8118",
    }
    data.update(extra)
    return data


def test_list_page(app, client, resident):
    with app.app_context():
        reports.create(resident, "water", "Няма вода", "бл. 21")
        reports.create(resident, "pothole", "Дупка", "ул. Калиакра")
    text = client.get("/reports/?kind=inquiry").get_data(as_text=True)
    assert "ул. Калиакра" in text
    assert "бл. 21" not in text


def test_list_page_empty_filter(client):
    text = client.get("/reports/?status=resolved").get_data(as_text=True)
    assert "Няма сигнали с тези филтри" in text


def test_new_needs_login(client):
    response = client.get("/reports/new")
    assert response.headers["Location"].startswith("/auth/login")


def test_new_form_for_inquiry(client, resident):
    text = client.get("/reports/new?kind=inquiry").get_data(as_text=True)
    assert "Дупка на пътя" in text
    assert "Спрян ток" not in text


def test_new_form_preselects_category(client, resident):
    text = client.get("/reports/new?category=power").get_data(as_text=True)
    assert 'value="power" checked' in text


def test_create_report(app, client, resident):
    response = client.post("/reports/new", data=form())
    assert response.headers["Location"] == "/reports/1"
    with app.app_context():
        report = reports.get_by_id(1)
    assert report["service"] == "vik"
    assert report["lat"] == 43.5752
    assert report["neighborhood"] == "Добротица"


def test_create_report_needs_description(app, client, resident):
    response = client.post("/reports/new", data=form(description="  "))
    assert response.headers["Location"].startswith("/reports/new")
    with app.app_context():
        assert reports.get_all() == []


def test_create_report_unknown_category(app, client, resident):
    client.post("/reports/new", data=form(category="aliens"))
    with app.app_context():
        assert reports.get_all() == []


def test_create_report_ignores_far_away_point(app, client, resident):
    client.post("/reports/new", data=form(lat="51.5", lng="hello"))
    with app.app_context():
        report = reports.get_by_id(1)
    assert report["lat"] is None
    assert report["lng"] is None


def test_create_report_with_photo(app, client, resident):
    data = form(photo=(io.BytesIO(PNG), "snimka.png"))
    client.post("/reports/new", data=data, content_type="multipart/form-data")
    with app.app_context():
        photo = reports.get_by_id(1)["photo"]
    assert photo.endswith(".png")
    assert client.get(f"/reports/photo/{photo}").data == PNG


def test_create_report_refuses_non_picture(app, client, resident):
    data = form(photo=(io.BytesIO(b"not a picture"), "virus.exe"))
    response = client.post(
        "/reports/new",
        data=data,
        content_type="multipart/form-data",
        follow_redirects=True,
    )
    assert "Снимката не беше запазена" in response.get_data(as_text=True)
    with app.app_context():
        assert reports.get_by_id(1)["photo"] is None


def test_detail_page(app, client, resident):
    with app.app_context():
        reports.create(resident, "water", "Няма вода в блока", "бл. 21")
    text = client.get("/reports/1").get_data(as_text=True)
    assert "Няма вода в блока" in text
    assert "ВиК Добрич" in text


def test_detail_missing_is_404(client):
    assert client.get("/reports/999").status_code == 404


def test_vote(app, client, resident):
    with app.app_context():
        reports.create(resident, "water", "А", "1")
    client.post("/reports/1/vote")
    client.post("/reports/1/vote")
    with app.app_context():
        assert votes.count(1) == 1
    assert "Вече сте отбелязали" in client.get("/reports/1").get_data(as_text=True)


def test_vote_needs_login(app, client):
    response = client.post("/reports/1/vote")
    assert response.headers["Location"].startswith("/auth/login")


def test_vote_missing_report(client, resident):
    assert client.post("/reports/999/vote").status_code == 404


def test_mine_shows_only_my_reports(app, client, resident):
    with app.app_context():
        reports.create(resident, "water", "Моят сигнал", "бл. 21")
    text = client.get("/reports/mine").get_data(as_text=True)
    assert "бл. 21" in text


def test_mine_empty(client, resident):
    assert "Още не сте подали" in client.get("/reports/mine").get_data(as_text=True)


def test_map_page(client):
    assert "Карта на сигналите" in client.get("/reports/map").get_data(as_text=True)


def test_points_json(app, client, resident):
    with app.app_context():
        reports.create(resident, "water", "А", "1", lat=43.57, lng=27.83)
    points = client.get("/reports/points.json").get_json()
    assert points[0]["category"] == "water"
    assert points[0]["lat"] == 43.57
