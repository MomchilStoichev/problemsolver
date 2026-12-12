# QA ISSUE-002: error pages were Flask's plain English pages with no way back.


def test_missing_page_is_in_bulgarian_with_way_home(client):
    response = client.get("/reports/9999")
    text = response.get_data(as_text=True)
    assert response.status_code == 404
    assert "Тази страница не съществува" in text
    assert 'href="/"' in text


def test_too_big_photo_explains_what_to_do(app, client, resident):
    app.config["MAX_CONTENT_LENGTH"] = 10
    response = client.post("/reports/new", data={"description": "x" * 100})
    assert response.status_code == 413
    assert "Снимката е твърде голяма" in response.get_data(as_text=True)
