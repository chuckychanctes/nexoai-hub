from fastapi.testclient import TestClient

from backend.main import app

client = TestClient(app)


def test_listar_modulos():
    response = client.get("/api/v1/modules")

    assert response.status_code == 200
    assert response.json()["success"] is True
    assert len(response.json()["data"]) == 12


def test_resumen_modulos():
    response = client.get("/api/v1/modules/summary")

    assert response.status_code == 200

    data = response.json()["data"]

    assert data["total"] == 12
    assert data["active"] == 1
    assert data["pending"] == 11


def test_obtener_modulo():
    response = client.get("/api/v1/modules/whatsapp")

    assert response.status_code == 200
    assert response.json()["data"]["id"] == "whatsapp"


def test_modulo_inexistente():
    response = client.get("/api/v1/modules/inexistente")

    assert response.status_code == 404

    assert response.json()["error"]["code"] == "MODULE_NOT_FOUND"
