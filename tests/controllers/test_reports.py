import io

from flask_template.models import reports, users, votes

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
    # The bot cannot tell what "нещо странно" is either, so nothing is saved.
    client.post(
        "/reports/new", data=form(category="aliens", description="Нещо странно")
    )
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
        neighbour = users.create("Съсед", "+359888200003", "sased@test.bg", "secret123")
        reports.create(neighbour, "water", "А", "1")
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


# QA ISSUE-001: the author could vote "И мен ме засяга" for their own report.
def test_author_cannot_vote_for_own_report(app, client, resident):
    with app.app_context():
        reports.create(resident, "water", "А", "бл. 21")
    assert "И мен ме засяга" not in client.get("/reports/1").get_data(as_text=True)
    client.post("/reports/1/vote")
    with app.app_context():
        assert votes.count(1) == 0


# QA ISSUE-003: a guest who taps a quick button lost the chosen problem at login.
def test_guest_keeps_chosen_problem_through_login(client):
    response = client.get("/reports/new?category=power")
    assert "next=/reports/new?category%3Dpower" in response.headers["Location"]


# The address is optional when the point is on the map ("Къде съм").
def test_create_report_with_point_and_no_address(app, client, resident):
    response = client.post("/reports/new", data=form(address=""))
    assert response.headers["Location"] == "/reports/1"
    with app.app_context():
        assert reports.get_by_id(1)["address"] == "Точка на картата"


def test_create_report_needs_address_or_point(app, client, resident):
    client.post("/reports/new", data=form(address="", lat="", lng=""))
    with app.app_context():
        assert reports.get_all() == []


def add_grouping_data(app, author):
    """A waiting report in Център, a resolved one in Дружба, one without a district."""
    with app.app_context():
        reports.create(author, "water", "А", "бл. 1", "Център")
        resolved = reports.create(author, "trash", "Б", "бл. 2", "Дружба")
        reports.update_status(resolved, "resolved")
        reports.create(author, "grass", "В", "бл. 3")


def test_list_is_grouped_by_status(app, client, resident):
    add_grouping_data(app, resident)
    text = client.get("/reports/").get_data(as_text=True)
    assert text.index("Чакат (2)") < text.index("Решени (1)")
    assert "Приети (" not in text  # empty groups are not shown


def test_list_grouped_by_neighborhood(app, client, resident):
    add_grouping_data(app, resident)
    text = client.get("/reports/?group=neighborhood").get_data(as_text=True)
    assert text.index("Център (1)") < text.index("Дружба (1)")
    assert text.index("Дружба (1)") < text.index("Без квартал (1)")


def test_groups_keep_filters(app, client, resident):
    add_grouping_data(app, resident)
    text = client.get("/reports/?group=neighborhood&status=resolved").get_data(
        as_text=True
    )
    assert "Дружба (1)" in text
    assert "Център (" not in text


# New problem type: fallen branches.
def test_fallen_branch_is_an_urgent_report_for_the_municipality(app, client, resident):
    assert "Паднал клон / дърво" in client.get("/reports/new?kind=urgent").get_data(
        as_text=True
    )
    client.post("/reports/new", data=form(category="branch"))
    with app.app_context():
        report = reports.get_by_id(1)
    assert report["kind"] == "urgent"
    assert report["service"] == "obshtina"


def test_routing_bot_json(client):
    data = client.get("/reports/route.json?text=спукана тръба, няма вода").get_json()
    assert data["category"] == "water"
    assert data["service_name"] == "ВиК Добрич"
    assert client.get("/reports/route.json?text=здравей").get_json() is None


def test_bot_picks_the_type_when_none_is_chosen(app, client, resident):
    client.post(
        "/reports/new",
        data={"description": "Няма ток от сутринта", "address": "бл. 5"},
    )
    with app.app_context():
        saved = reports.get_all()[0]
    assert saved["category"] == "power"
    assert saved["service"] == "erp"


def test_form_has_the_bot(client, resident):
    assert "data-bot-input" in client.get("/reports/new").get_data(as_text=True)
