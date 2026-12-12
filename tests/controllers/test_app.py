def test_pages_link_the_app_manifest(client):
    text = client.get("/").get_data(as_text=True)
    assert "manifest.webmanifest" in text
    assert "apple-touch-icon" in text


def test_manifest_and_icons_exist(client):
    manifest = client.get("/static/manifest.webmanifest")
    assert manifest.status_code == 200
    assert b"DobrichAlert" in manifest.data
    assert client.get("/static/icons/icon-192.png").status_code == 200
    assert client.get("/static/icons/icon-512.png").status_code == 200


def test_service_worker_is_served_from_the_root(client):
    response = client.get("/sw.js")
    assert response.status_code == 200
    assert "javascript" in response.content_type
    assert b"caches" in response.data


def test_offline_page(client):
    text = client.get("/offline").get_data(as_text=True)
    assert "Няма интернет" in text
