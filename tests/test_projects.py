from uuid import uuid4


def crear_proyecto_prueba(admin_client):
    response = admin_client.post(
        "/api/v1/projects",
        json={
            "name": "Archivo Enigma",
            "description": "Proyecto de prueba",
        },
    )

    assert response.status_code == 201

    return response.json()["data"]


def test_listar_proyectos(admin_client):
    response = admin_client.get("/api/v1/projects")

    assert response.status_code == 200
    assert response.json()["success"] is True
    assert response.json()["data"] == []


def test_crear_proyecto(admin_client):
    project = crear_proyecto_prueba(admin_client)

    assert project["name"] == "Archivo Enigma"
    assert project["status"] == "active"
    assert "id" in project


def test_obtener_proyecto(admin_client):
    project = crear_proyecto_prueba(admin_client)

    response = admin_client.get(f"/api/v1/projects/{project['id']}")

    assert response.status_code == 200
    assert response.json()["data"]["id"] == project["id"]


def test_actualizar_proyecto(admin_client):
    project = crear_proyecto_prueba(admin_client)

    response = admin_client.patch(
        f"/api/v1/projects/{project['id']}",
        json={
            "name": "Archivo Enigma actualizado",
        },
    )

    assert response.status_code == 200
    assert response.json()["data"]["name"] == "Archivo Enigma actualizado"


def test_eliminar_proyecto(admin_client):
    project = crear_proyecto_prueba(admin_client)

    response = admin_client.delete(f"/api/v1/projects/{project['id']}")

    assert response.status_code == 200

    response = admin_client.get(f"/api/v1/projects/{project['id']}")

    assert response.status_code == 404


def test_proyecto_inexistente(admin_client):
    response = admin_client.get(f"/api/v1/projects/{uuid4()}")

    assert response.status_code == 404
    assert response.json()["error"]["code"] == "PROJECT_NOT_FOUND"


def test_proyecto_invalido(admin_client):
    response = admin_client.post(
        "/api/v1/projects",
        json={"name": "A"},
    )

    assert response.status_code == 422
    assert response.json()["error"]["code"] == "VALIDATION_ERROR"
