from datetime import UTC, datetime, timedelta
from uuid import UUID, uuid4

import pytest

from backend.models.api_key import APIKey
from backend.models.project import Project
from backend.models.user import User
from backend.security.token import create_access_token


@pytest.fixture
def machine_context(admin_client):
    project_response = admin_client.post(
        "/api/v1/projects",
        json={
            "name": "Archivo Enigma",
            "description": "Proyecto de prueba externa",
        },
    )

    assert project_response.status_code == 201

    project_id = project_response.json()["data"]["id"]

    key_response = admin_client.post(
        f"/api/v1/projects/{project_id}/api-keys",
        json={
            "name": "n8n Archivo Enigma",
            "scopes": ["project:read"],
            "expires_in_days": 30,
        },
    )

    assert key_response.status_code == 201

    key = key_response.json()["data"]

    return {
        "project_id": project_id,
        "key": key,
        "url": (f"/api/v1/machine/projects/{project_id}"),
    }


def machine_headers(context):
    return {
        "X-API-Key": context["key"]["api_key"],
        "Authorization": "",
    }


def test_machine_api_key_valida(
    admin_client,
    machine_context,
):
    response = admin_client.get(
        machine_context["url"],
        headers=machine_headers(machine_context),
    )

    assert response.status_code == 200
    assert response.json()["success"] is True

    data = response.json()["data"]

    assert data["id"] == machine_context["project_id"]
    assert data["name"] == "Archivo Enigma"


def test_machine_sin_api_key(
    admin_client,
    machine_context,
):
    response = admin_client.get(
        machine_context["url"],
        headers={"Authorization": ""},
    )

    assert response.status_code == 401


def test_machine_api_key_invalida(
    admin_client,
    machine_context,
):
    response = admin_client.get(
        machine_context["url"],
        headers={
            "X-API-Key": "clave-invalida",
            "Authorization": "",
        },
    )

    assert response.status_code == 401


def test_machine_api_key_manipulada(
    admin_client,
    machine_context,
):
    headers = machine_headers(machine_context)

    headers["X-API-Key"] += "x"

    response = admin_client.get(
        machine_context["url"],
        headers=headers,
    )

    assert response.status_code == 401


def test_machine_api_key_revocada(
    admin_client,
    machine_context,
):
    project_id = machine_context["project_id"]
    key_id = machine_context["key"]["id"]

    revoked = admin_client.delete(f"/api/v1/projects/{project_id}/api-keys/{key_id}")

    assert revoked.status_code == 200

    response = admin_client.get(
        machine_context["url"],
        headers=machine_headers(machine_context),
    )

    assert response.status_code == 401


def test_machine_api_key_expirada(
    admin_client,
    machine_context,
    session_factory,
):
    with session_factory() as db:
        key = db.get(
            APIKey,
            UUID(machine_context["key"]["id"]),
        )

        key.expires_at = datetime.now(UTC) - timedelta(days=1)

        db.commit()

    response = admin_client.get(
        machine_context["url"],
        headers=machine_headers(machine_context),
    )

    assert response.status_code == 401


def test_machine_scope_insuficiente(
    admin_client,
    machine_context,
    session_factory,
):
    with session_factory() as db:
        key = db.get(
            APIKey,
            UUID(machine_context["key"]["id"]),
        )

        key.scopes = ["automations:read"]

        db.commit()

    response = admin_client.get(
        machine_context["url"],
        headers=machine_headers(machine_context),
    )

    assert response.status_code == 403


def test_machine_proyecto_ajeno(
    admin_client,
    machine_context,
):
    other = admin_client.post(
        "/api/v1/projects",
        json={"name": "Bonsai Store"},
    )

    assert other.status_code == 201

    other_id = other.json()["data"]["id"]

    response = admin_client.get(
        f"/api/v1/machine/projects/{other_id}",
        headers=machine_headers(machine_context),
    )

    assert response.status_code == 404


def test_machine_proyecto_inexistente(
    admin_client,
    machine_context,
):
    response = admin_client.get(
        f"/api/v1/machine/projects/{uuid4()}",
        headers=machine_headers(machine_context),
    )

    assert response.status_code == 404


def test_machine_registra_ultimo_uso(
    admin_client,
    machine_context,
    session_factory,
):
    key_id = UUID(machine_context["key"]["id"])

    with session_factory() as db:
        key = db.get(APIKey, key_id)
        assert key.last_used_at is None

    response = admin_client.get(
        machine_context["url"],
        headers=machine_headers(machine_context),
    )

    assert response.status_code == 200

    with session_factory() as db:
        key = db.get(APIKey, key_id)
        assert key.last_used_at is not None


def test_machine_proyecto_inactivo(
    admin_client,
    machine_context,
    session_factory,
):
    with session_factory() as db:
        project = db.get(
            Project,
            UUID(machine_context["project_id"]),
        )

        project.status = "inactive"

        db.commit()

    response = admin_client.get(
        machine_context["url"],
        headers=machine_headers(machine_context),
    )

    assert response.status_code == 401


def test_machine_creador_inactivo(
    admin_client,
    machine_context,
    session_factory,
):
    with session_factory() as db:
        user = db.get(
            User,
            UUID(machine_context["key"]["created_by"]),
        )

        user.is_active = False

        db.commit()

    response = admin_client.get(
        machine_context["url"],
        headers=machine_headers(machine_context),
    )

    assert response.status_code == 401


def test_machine_jwt_no_reemplaza_api_key(
    admin_client,
    machine_context,
):
    user_id = UUID(machine_context["key"]["created_by"])

    token = create_access_token(user_id)

    response = admin_client.get(
        machine_context["url"],
        headers={
            "Authorization": f"Bearer {token}",
        },
    )

    assert response.status_code == 401


def test_machine_api_key_no_reemplaza_jwt(
    admin_client,
    machine_context,
):
    project_id = machine_context["project_id"]

    response = admin_client.get(
        f"/api/v1/projects/{project_id}",
        headers=machine_headers(machine_context),
    )

    assert response.status_code == 401


def test_machine_no_expone_secretos(
    admin_client,
    machine_context,
):
    response = admin_client.get(
        machine_context["url"],
        headers=machine_headers(machine_context),
    )

    assert response.status_code == 200

    data = response.json()["data"]

    assert "api_key" not in data
    assert "key_hash" not in data
    assert "password_hash" not in data

    assert machine_context["key"]["api_key"] not in response.text


def test_machine_no_permite_cache(
    admin_client,
    machine_context,
):
    response = admin_client.get(
        machine_context["url"],
        headers=machine_headers(machine_context),
    )

    assert response.status_code == 200
    assert response.headers["Cache-Control"] == "no-store"


def test_machine_acceso_denegado_no_registra_uso(
    admin_client,
    machine_context,
    session_factory,
):
    response = admin_client.get(
        f"/api/v1/machine/projects/{uuid4()}",
        headers=machine_headers(machine_context),
    )

    assert response.status_code == 404

    with session_factory() as db:
        key = db.get(
            APIKey,
            UUID(machine_context["key"]["id"]),
        )

        assert key.last_used_at is None
