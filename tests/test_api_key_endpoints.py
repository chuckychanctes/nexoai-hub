from uuid import uuid4

import pytest

from backend.models.project_member import ProjectMember
from backend.models.user import User
from backend.security.password import hash_password
from backend.security.roles import ProjectRole
from backend.security.token import create_access_token

KEY_DATA = {
    "name": "n8n Archivo Enigma",
    "scopes": ["project:read"],
    "expires_in_days": 30,
}


@pytest.fixture
def key_project(admin_client):
    response = admin_client.post(
        "/api/v1/projects",
        json={
            "name": "Archivo Enigma",
            "description": "Proyecto de prueba",
        },
    )

    assert response.status_code == 201

    return response.json()["data"]["id"]


def key_url(project_id):
    return f"/api/v1/projects/{project_id}/api-keys"


def create_key(client, project_id):
    response = client.post(
        key_url(project_id),
        json=KEY_DATA,
    )

    assert response.status_code == 201

    return response.json()["data"]


def user_headers(
    session_factory,
    project_id=None,
    role=None,
):
    from uuid import UUID

    with session_factory() as db:
        user = User(
            email=f"{uuid4().hex}@example.com",
            full_name="Usuario de prueba",
            password_hash=hash_password("PruebaSegura123!"),
            is_active=True,
            is_superuser=False,
        )

        db.add(user)
        db.flush()

        if project_id is not None and role is not None:
            db.add(
                ProjectMember(
                    user_id=user.id,
                    project_id=UUID(project_id),
                    role=role.value,
                )
            )

        db.commit()

        token = create_access_token(user.id)

    return {
        "Authorization": f"Bearer {token}",
    }


def test_endpoint_crear_api_key(
    admin_client,
    key_project,
):
    result = create_key(admin_client, key_project)

    assert result["api_key"].startswith("nxh_")
    assert result["project_id"] == key_project
    assert result["is_active"] is True
    assert "key_hash" not in result


def test_creacion_no_cache(
    admin_client,
    key_project,
):
    response = admin_client.post(
        key_url(key_project),
        json=KEY_DATA,
    )

    assert response.status_code == 201
    assert response.headers["Cache-Control"] == "no-store"
    assert response.headers["Pragma"] == "no-cache"


def test_endpoint_listar_api_keys(
    admin_client,
    key_project,
):
    create_key(admin_client, key_project)

    response = admin_client.get(key_url(key_project))

    assert response.status_code == 200

    data = response.json()["data"]

    assert len(data) == 1
    assert "api_key" not in data[0]
    assert "key_hash" not in data[0]


def test_endpoint_consultar_api_key(
    admin_client,
    key_project,
):
    created = create_key(
        admin_client,
        key_project,
    )

    response = admin_client.get(f"{key_url(key_project)}/{created['id']}")

    assert response.status_code == 200

    data = response.json()["data"]

    assert data["id"] == created["id"]
    assert "api_key" not in data
    assert "key_hash" not in data


def test_endpoint_revocar_api_key(
    admin_client,
    key_project,
):
    created = create_key(
        admin_client,
        key_project,
    )

    response = admin_client.delete(f"{key_url(key_project)}/{created['id']}")

    assert response.status_code == 200

    data = response.json()["data"]

    assert data["is_active"] is False
    assert data["revoked_at"] is not None


def test_endpoint_revocacion_idempotente(
    admin_client,
    key_project,
):
    created = create_key(
        admin_client,
        key_project,
    )

    url = f"{key_url(key_project)}/{created['id']}"

    first = admin_client.delete(url)
    second = admin_client.delete(url)

    assert first.status_code == 200
    assert second.status_code == 200

    assert first.json()["data"]["revoked_at"] == second.json()["data"]["revoked_at"]


def test_endpoint_api_key_inexistente(
    admin_client,
    key_project,
):
    response = admin_client.get(f"{key_url(key_project)}/{uuid4()}")

    assert response.status_code == 404


def test_endpoint_sin_token(client):
    response = client.get(key_url(str(uuid4())))

    assert response.status_code == 401


def test_endpoint_crear_sin_token(client):
    response = client.post(
        key_url(str(uuid4())),
        json=KEY_DATA,
    )

    assert response.status_code == 401


def test_endpoint_usuario_ajeno(
    admin_client,
    key_project,
    session_factory,
):
    headers = user_headers(session_factory)

    response = admin_client.get(
        key_url(key_project),
        headers=headers,
    )

    assert response.status_code == 404


@pytest.mark.parametrize(
    "role",
    [
        ProjectRole.ADMIN,
        ProjectRole.OPERATOR,
        ProjectRole.VIEWER,
    ],
)
def test_endpoint_rol_sin_permiso(
    admin_client,
    key_project,
    session_factory,
    role,
):
    headers = user_headers(
        session_factory,
        key_project,
        role,
    )

    response = admin_client.post(
        key_url(key_project),
        json=KEY_DATA,
        headers=headers,
    )

    assert response.status_code == 403


def test_endpoint_owner_autorizado(
    client,
    session_factory,
):
    headers = user_headers(session_factory)

    project = client.post(
        "/api/v1/projects",
        headers=headers,
        json={"name": "Proyecto del propietario"},
    )

    assert project.status_code == 201

    project_id = project.json()["data"]["id"]

    response = client.post(
        key_url(project_id),
        json=KEY_DATA,
        headers=headers,
    )

    assert response.status_code == 201


def test_endpoint_scope_invalido(
    admin_client,
    key_project,
):
    response = admin_client.post(
        key_url(key_project),
        json={
            "name": "Clave invalida",
            "scopes": ["admin:all"],
        },
    )

    assert response.status_code == 422


def test_endpoint_vencimiento_invalido(
    admin_client,
    key_project,
):
    response = admin_client.post(
        key_url(key_project),
        json={
            **KEY_DATA,
            "expires_in_days": 366,
        },
    )

    assert response.status_code == 422


def test_endpoint_clave_otro_proyecto(
    admin_client,
    key_project,
):
    created = create_key(
        admin_client,
        key_project,
    )

    other = admin_client.post(
        "/api/v1/projects",
        json={"name": "Otro proyecto"},
    )

    assert other.status_code == 201

    other_id = other.json()["data"]["id"]

    response = admin_client.get(f"{key_url(other_id)}/{created['id']}")

    assert response.status_code == 404


def test_endpoint_api_key_no_reemplaza_jwt(
    admin_client,
    key_project,
):
    created = create_key(
        admin_client,
        key_project,
    )

    response = admin_client.get(
        key_url(key_project),
        headers={
            "Authorization": (f"Bearer {created['api_key']}"),
            "X-API-Key": created["api_key"],
        },
    )

    assert response.status_code == 401
