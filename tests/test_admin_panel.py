from fastapi.testclient import TestClient

from backend.main import app

client = TestClient(app)


def test_admin_panel_serves_html():
    response = client.get("/admin")

    assert response.status_code == 200
    assert "text/html" in response.headers["content-type"]
    assert "NexoAI Hub" in response.text
    assert "/static/css/admin.css" in response.text
    assert "/static/js/admin.js" in response.text


def test_admin_panel_static_assets():
    css_response = client.get("/static/css/admin.css")
    js_response = client.get("/static/js/admin.js")

    assert css_response.status_code == 200
    assert js_response.status_code == 200
    assert "API_BASE" in js_response.text
