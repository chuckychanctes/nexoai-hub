from backend.models.user import User
from backend.security.password import hash_password
from backend.security.token import create_access_token

PROJECTS_URL = "/api/v1/projects"


def create_user(
    session_factory,
    email,
    superuser=False,
):
    with session_factory() as db:
        user = User(
            email=email,
            full_name="Usuario de pruebas",
            password_hash=hash_password("PruebaSegura123!"),
            is_active=True,
            is_superuser=superuser,
        )

        db.add(user)
        db.commit()

        token = create_access_token(user.id)

        return str(user.id), {"Authorization": f"Bearer {token}"}


def create_project(client, headers):
    response = client.post(
        PROJECTS_URL,
        headers=headers,
        json={
            "name": "Proyecto privado",
            "description": "Prueba de permisos",
        },
    )

    assert response.status_code == 201

    return response.json()["data"]["id"]


def add_member(
    client,
    project_id,
    headers,
    user_id,
    role,
):
    return client.post(
        f"{PROJECTS_URL}/{project_id}/members",
        headers=headers,
        json={
            "user_id": user_id,
            "role": role,
        },
    )


def setup_project(client, session_factory):
    owner_id, owner_headers = create_user(
        session_factory,
        "owner@example.com",
    )

    project_id = create_project(
        client,
        owner_headers,
    )

    return owner_id, owner_headers, project_id


def test_proyectos_sin_token(client):
    response = client.get(PROJECTS_URL)

    assert response.status_code == 401


def test_crear_proyecto_sin_token(client):
    response = client.post(
        PROJECTS_URL,
        json={"name": "Proyecto"},
    )

    assert response.status_code == 401


def test_creador_es_owner(client, session_factory):
    owner_id, headers, project_id = setup_project(
        client,
        session_factory,
    )

    response = client.get(
        f"{PROJECTS_URL}/{project_id}/members",
        headers=headers,
    )

    assert response.status_code == 200

    members = response.json()["data"]

    assert len(members) == 1
    assert members[0]["user_id"] == owner_id
    assert members[0]["role"] == "owner"


def test_aislamiento_listado(
    client,
    session_factory,
):
    _, _, _ = setup_project(
        client,
        session_factory,
    )

    _, outsider_headers = create_user(
        session_factory,
        "externo@example.com",
    )

    response = client.get(
        PROJECTS_URL,
        headers=outsider_headers,
    )

    assert response.status_code == 200
    assert response.json()["data"] == []


def test_proyecto_ajeno_no_visible(
    client,
    session_factory,
):
    _, _, project_id = setup_project(
        client,
        session_factory,
    )

    _, headers = create_user(
        session_factory,
        "externo@example.com",
    )

    response = client.get(
        f"{PROJECTS_URL}/{project_id}",
        headers=headers,
    )

    assert response.status_code == 404


def test_superuser_ve_todos(
    client,
    session_factory,
):
    setup_project(client, session_factory)

    _, headers = create_user(
        session_factory,
        "superuser@example.com",
        superuser=True,
    )

    response = client.get(
        PROJECTS_URL,
        headers=headers,
    )

    assert response.status_code == 200
    assert len(response.json()["data"]) == 1


def test_viewer_puede_leer(
    client,
    session_factory,
):
    _, owner_headers, project_id = setup_project(
        client,
        session_factory,
    )

    user_id, headers = create_user(
        session_factory,
        "viewer@example.com",
    )

    response = add_member(
        client,
        project_id,
        owner_headers,
        user_id,
        "viewer",
    )

    assert response.status_code == 201

    response = client.get(
        f"{PROJECTS_URL}/{project_id}",
        headers=headers,
    )

    assert response.status_code == 200


def test_viewer_no_puede_editar(
    client,
    session_factory,
):
    _, owner_headers, project_id = setup_project(
        client,
        session_factory,
    )

    user_id, headers = create_user(
        session_factory,
        "viewer@example.com",
    )

    assert (
        add_member(
            client,
            project_id,
            owner_headers,
            user_id,
            "viewer",
        ).status_code
        == 201
    )

    response = client.patch(
        f"{PROJECTS_URL}/{project_id}",
        headers=headers,
        json={"name": "Nombre modificado"},
    )

    assert response.status_code == 403


def test_operator_no_puede_eliminar(
    client,
    session_factory,
):
    _, owner_headers, project_id = setup_project(
        client,
        session_factory,
    )

    user_id, headers = create_user(
        session_factory,
        "operator@example.com",
    )

    assert (
        add_member(
            client,
            project_id,
            owner_headers,
            user_id,
            "operator",
        ).status_code
        == 201
    )

    response = client.delete(
        f"{PROJECTS_URL}/{project_id}",
        headers=headers,
    )

    assert response.status_code == 403


def test_admin_puede_editar(
    client,
    session_factory,
):
    _, owner_headers, project_id = setup_project(
        client,
        session_factory,
    )

    user_id, headers = create_user(
        session_factory,
        "admin@example.com",
    )

    assert (
        add_member(
            client,
            project_id,
            owner_headers,
            user_id,
            "admin",
        ).status_code
        == 201
    )

    response = client.patch(
        f"{PROJECTS_URL}/{project_id}",
        headers=headers,
        json={"name": "Proyecto actualizado"},
    )

    assert response.status_code == 200


def test_admin_no_puede_eliminar(
    client,
    session_factory,
):
    _, owner_headers, project_id = setup_project(
        client,
        session_factory,
    )

    user_id, headers = create_user(
        session_factory,
        "admin@example.com",
    )

    assert (
        add_member(
            client,
            project_id,
            owner_headers,
            user_id,
            "admin",
        ).status_code
        == 201
    )

    response = client.delete(
        f"{PROJECTS_URL}/{project_id}",
        headers=headers,
    )

    assert response.status_code == 403


def test_admin_no_puede_asignar_admin(
    client,
    session_factory,
):
    _, owner_headers, project_id = setup_project(
        client,
        session_factory,
    )

    admin_id, admin_headers = create_user(
        session_factory,
        "admin@example.com",
    )

    target_id, _ = create_user(
        session_factory,
        "target@example.com",
    )

    assert (
        add_member(
            client,
            project_id,
            owner_headers,
            admin_id,
            "admin",
        ).status_code
        == 201
    )

    response = add_member(
        client,
        project_id,
        admin_headers,
        target_id,
        "admin",
    )

    assert response.status_code == 403


def test_owner_protegido(
    client,
    session_factory,
):
    owner_id, headers, project_id = setup_project(
        client,
        session_factory,
    )

    response = client.delete(
        f"{PROJECTS_URL}/{project_id}/members/{owner_id}",
        headers=headers,
    )

    assert response.status_code == 403


def test_no_asignar_owner_desde_api(
    client,
    session_factory,
):
    _, headers, project_id = setup_project(
        client,
        session_factory,
    )

    target_id, _ = create_user(
        session_factory,
        "target@example.com",
    )

    response = add_member(
        client,
        project_id,
        headers,
        target_id,
        "owner",
    )

    assert response.status_code == 403


def test_revocar_membresia(
    client,
    session_factory,
):
    _, owner_headers, project_id = setup_project(
        client,
        session_factory,
    )

    target_id, target_headers = create_user(
        session_factory,
        "target@example.com",
    )

    assert (
        add_member(
            client,
            project_id,
            owner_headers,
            target_id,
            "viewer",
        ).status_code
        == 201
    )

    url = f"{PROJECTS_URL}/{project_id}"

    assert (
        client.get(
            url,
            headers=target_headers,
        ).status_code
        == 200
    )

    response = client.delete(
        f"{url}/members/{target_id}",
        headers=owner_headers,
    )

    assert response.status_code == 200

    assert (
        client.get(
            url,
            headers=target_headers,
        ).status_code
        == 404
    )


def test_database_requiere_superuser(
    client,
    session_factory,
):
    _, headers = create_user(
        session_factory,
        "normal@example.com",
    )

    response = client.get(
        "/api/v1/system/database",
        headers=headers,
    )

    assert response.status_code == 403
