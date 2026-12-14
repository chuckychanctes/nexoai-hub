from uuid import uuid4

import pytest
from fastapi.testclient import TestClient

from backend.main import app
from backend.services.project_service import PROJECTS

client = TestClient(app)


@pytest.fixture(autouse=True)
def limpiar_proyectos():
    PROJECTS.clear()

    yield

    PROJECTS.clear()


def crear_proyecto_prueba():
    response = client.post(
        "/api/v1/projects",
        json={
            "name": "Archivo Enigma",
            "description": "Proyecto de prueba",
        },
    )

    assert response.status_code == 201

    return response.json()["data"]


def test_listar_proyectos():
    response = client.get("/api/v1/projects")

    assert response.status_code == 200
    assert response.json()["data"] == []


def test_crear_proyecto():
    project = crear_proyecto_prueba()

    assert project["name"] == "Archivo Enigma"
    assert project["status"] == "active"


def test_obtener_proyecto():
    project = crear_proyecto_prueba()

    response = client.get(f"/api/v1/projects/{project['id']}")

    assert response.status_code == 200
    assert response.json()["data"]["id"] == project["id"]


def test_actualizar_proyecto():
    project = crear_proyecto_prueba()

    response = client.patch(
        f"/api/v1/projects/{project['id']}",
        json={"name": "Archivo Enigma actualizado"},
    )

    assert response.status_code == 200

    assert response.json()["data"]["name"] == "Archivo Enigma actualizado"


def test_eliminar_proyecto():
    project = crear_proyecto_prueba()

    response = client.delete(f"/api/v1/projects/{project['id']}")

    assert response.status_code == 200

    response = client.get(f"/api/v1/projects/{project['id']}")

    assert response.status_code == 404


def test_proyecto_inexistente():
    response = client.get(f"/api/v1/projects/{uuid4()}")

    assert response.status_code == 404

    assert response.json()["error"]["code"] == "PROJECT_NOT_FOUND"


def test_proyecto_invalido():
    response = client.post(
        "/api/v1/projects",
        json={"name": "A"},
    )

    assert response.status_code == 422

    assert response.json()["error"]["code"] == "VALIDATION_ERROR"
