from datetime import timedelta
from uuid import uuid4

import jwt
import pytest
from jwt.exceptions import (
    ExpiredSignatureError,
    InvalidTokenError,
)

from backend.core.config import settings
from backend.security.password import (
    hash_password,
    verify_password,
)
from backend.security.token import (
    create_access_token,
    decode_access_token,
)


def test_hash_password():
    password = "PruebaSegura123!"

    hashed = hash_password(password)

    assert hashed != password
    assert hashed.startswith("$argon2id$")


def test_password_correcta():
    password = "PruebaSegura123!"

    hashed = hash_password(password)

    assert verify_password(password, hashed) is True


def test_password_incorrecta():
    hashed = hash_password("PruebaSegura123!")

    assert verify_password("Incorrecta123!", hashed) is False


def test_hashes_diferentes():
    password = "PruebaSegura123!"

    first = hash_password(password)
    second = hash_password(password)

    assert first != second
    assert verify_password(password, first)
    assert verify_password(password, second)


def test_crear_access_token():
    user_id = uuid4()

    token = create_access_token(user_id)

    assert isinstance(token, str)
    assert len(token.split(".")) == 3


def test_validar_access_token():
    user_id = uuid4()

    token = create_access_token(user_id)

    assert decode_access_token(token) == user_id


def test_token_expirado():
    token = create_access_token(
        uuid4(),
        expires_delta=timedelta(minutes=-1),
    )

    with pytest.raises(ExpiredSignatureError):
        decode_access_token(token)


def test_token_invalido():
    with pytest.raises(InvalidTokenError):
        decode_access_token("token.invalido.prueba")


def test_token_firma_incorrecta():
    token = create_access_token(uuid4())

    payload = jwt.decode(
        token,
        options={"verify_signature": False},
    )

    invalid_token = jwt.encode(
        payload,
        "a" * 64,
        algorithm=settings.jwt_algorithm,
    )

    with pytest.raises(InvalidTokenError):
        decode_access_token(invalid_token)


def test_token_audiencia_incorrecta():
    token = create_access_token(uuid4())

    payload = jwt.decode(
        token,
        options={"verify_signature": False},
    )

    payload["aud"] = "otra-aplicacion"

    invalid_token = jwt.encode(
        payload,
        settings.jwt_secret_key.get_secret_value(),
        algorithm=settings.jwt_algorithm,
    )

    with pytest.raises(InvalidTokenError):
        decode_access_token(invalid_token)


def test_token_tipo_incorrecto():
    token = create_access_token(uuid4())

    payload = jwt.decode(
        token,
        options={"verify_signature": False},
    )

    payload["type"] = "refresh"

    invalid_token = jwt.encode(
        payload,
        settings.jwt_secret_key.get_secret_value(),
        algorithm=settings.jwt_algorithm,
    )

    with pytest.raises(InvalidTokenError):
        decode_access_token(invalid_token)
