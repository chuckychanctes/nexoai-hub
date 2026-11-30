from fastapi.testclient import TestClient

from backend.main import app

client = TestClient(app)


def test_inicio():
    response = client.get("/")

    assert response.status_code == 200
    assert response.json()["nombre"] == "NexoAI Hub"
    assert response.json()["estado"] == "online"


def test_health():
    response = client.get("/health")

    assert response.status_code == 200
    assert response.json()["status"] == "ok"


def test_informacion():
    response = client.get("/api/v1/info")

    assert response.status_code == 200

    data = response.json()

    assert data["etapa"] == 1
    assert data["modulos"]["backend"] == "active"


def test_ruta_inexistente():
    response = client.get("/ruta-inexistente")

    assert response.status_code == 404


def test_documentacion():
    response = client.get("/docs")

    assert response.status_code == 200
