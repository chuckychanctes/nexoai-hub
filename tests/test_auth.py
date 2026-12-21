from datetime import timedelta
from uuid import uuid4

from backend.repositories.user_repository import UserRepository
from backend.security.token import create_access_token

REGISTER_URL = "/api/v1/auth/register"
LOGIN_URL = "/api/v1/auth/login"
ME_URL = "/api/v1/auth/me"

EMAIL = "usuario@example.com"
PASSWORD = "PruebaSegura123!"


def registrar_usuario(client):
    response = client.post(
        REGISTER_URL,
        json={
            "email": EMAIL,
            "full_name": "Usuario de prueba",
            "password": PASSWORD,
        },
    )

    assert response.status_code == 201

    return response.json()["data"]


def iniciar_sesion(client):
    response = client.post(
        LOGIN_URL,
        data={
            "username": EMAIL,
            "password": PASSWORD,
        },
    )

    assert response.status_code == 200

    return response.json()["access_token"]


def auth_headers(token):
    return {"Authorization": f"Bearer {token}"}


def test_registrar_usuario(client):
    user = registrar_usuario(client)

    assert user["email"] == EMAIL
    assert user["is_active"] is True
    assert user["is_superuser"] is False


def test_registro_no_expone_password(client):
    user = registrar_usuario(client)

    assert "password" not in user
    assert "password_hash" not in user


def test_registro_email_duplicado(client):
    registrar_usuario(client)

    response = client.post(
        REGISTER_URL,
        json={
            "email": EMAIL.upper(),
            "full_name": "Otro usuario",
            "password": PASSWORD,
        },
    )

    assert response.status_code == 409


def test_registro_password_invalida(client):
    response = client.post(
        REGISTER_URL,
        json={
            "email": EMAIL,
            "full_name": "Usuario de prueba",
            "password": "abc",
        },
    )

    assert response.status_code == 422


def test_registro_superuser_rechazado(client):
    response = client.post(
        REGISTER_URL,
        json={
            "email": EMAIL,
            "full_name": "Usuario de prueba",
            "password": PASSWORD,
            "is_superuser": True,
        },
    )

    assert response.status_code == 422


def test_login_correcto(client):
    registrar_usuario(client)

    response = client.post(
        LOGIN_URL,
        data={
            "username": EMAIL,
            "password": PASSWORD,
        },
    )

    assert response.status_code == 200

    data = response.json()

    assert "access_token" in data
    assert data["token_type"] == "bearer"
    assert data["expires_in"] > 0


def test_login_password_incorrecta(client):
    registrar_usuario(client)

    response = client.post(
        LOGIN_URL,
        data={
            "username": EMAIL,
            "password": "PasswordIncorrecta!",
        },
    )

    assert response.status_code == 401


def test_login_usuario_inexistente(client):
    response = client.post(
        LOGIN_URL,
        data={
            "username": EMAIL,
            "password": PASSWORD,
        },
    )

    assert response.status_code == 401


def test_login_usuario_inactivo(
    client,
    session_factory,
):
    registrar_usuario(client)

    with session_factory() as db:
        repository = UserRepository(db)

        user = repository.get_by_email(EMAIL)

        user.is_active = False

        db.commit()

    response = client.post(
        LOGIN_URL,
        data={
            "username": EMAIL,
            "password": PASSWORD,
        },
    )

    assert response.status_code == 401


def test_me_usuario_autenticado(client):
    registrar_usuario(client)

    token = iniciar_sesion(client)

    response = client.get(
        ME_URL,
        headers=auth_headers(token),
    )

    assert response.status_code == 200

    data = response.json()["data"]

    assert data["email"] == EMAIL
    assert "password_hash" not in data


def test_me_sin_token(client):
    response = client.get(ME_URL)

    assert response.status_code == 401


def test_me_token_invalido(client):
    response = client.get(
        ME_URL,
        headers=auth_headers("token-invalido"),
    )

    assert response.status_code == 401


def test_me_token_expirado(client):
    token = create_access_token(
        uuid4(),
        expires_delta=timedelta(minutes=-1),
    )

    response = client.get(
        ME_URL,
        headers=auth_headers(token),
    )

    assert response.status_code == 401


def test_me_usuario_inexistente(client):
    token = create_access_token(uuid4())

    response = client.get(
        ME_URL,
        headers=auth_headers(token),
    )

    assert response.status_code == 401


def test_token_usuario_desactivado(
    client,
    session_factory,
):
    registrar_usuario(client)

    token = iniciar_sesion(client)

    with session_factory() as db:
        repository = UserRepository(db)

        user = repository.get_by_email(EMAIL)

        user.is_active = False

        db.commit()

    response = client.get(
        ME_URL,
        headers=auth_headers(token),
    )

    assert response.status_code == 401


def test_validacion_no_expone_password(client):
    password = "abc123"

    response = client.post(
        REGISTER_URL,
        json={
            "email": EMAIL,
            "full_name": "Usuario de prueba",
            "password": password,
        },
    )

    assert response.status_code == 422
    assert password not in response.text
