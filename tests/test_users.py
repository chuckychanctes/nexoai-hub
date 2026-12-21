from uuid import uuid4

import pytest
from pydantic import ValidationError
from sqlalchemy import inspect
from sqlalchemy.exc import IntegrityError

from backend.models.user import User
from backend.repositories.user_repository import UserRepository
from backend.schemas.user import UserCreate, UserSchema
from backend.security.password import hash_password, verify_password


def crear_usuario(
    db,
    email="usuario@example.com",
):
    repository = UserRepository(db)

    user = User(
        email=email,
        full_name="Usuario de prueba",
        password_hash=hash_password("PruebaSegura123!"),
    )

    repository.create(user)
    db.commit()

    return user


def test_tabla_users(test_engine):
    inspector = inspect(test_engine)

    assert "users" in inspector.get_table_names()


def test_crear_usuario(session_factory):
    with session_factory() as db:
        user = crear_usuario(db)

        assert user.id is not None
        assert user.is_active is True
        assert user.is_superuser is False


def test_buscar_usuario_por_id(session_factory):
    with session_factory() as db:
        user = crear_usuario(db)

        repository = UserRepository(db)

        result = repository.get_by_id(user.id)

        assert result is not None
        assert result.email == user.email


def test_buscar_usuario_por_email(session_factory):
    with session_factory() as db:
        crear_usuario(db)

        repository = UserRepository(db)

        result = repository.get_by_email("USUARIO@EXAMPLE.COM")

        assert result is not None


def test_usuario_inexistente(session_factory):
    with session_factory() as db:
        repository = UserRepository(db)

        assert repository.get_by_id(uuid4()) is None


def test_email_duplicado(session_factory):
    with session_factory() as db:
        crear_usuario(db)

        with pytest.raises(IntegrityError):
            crear_usuario(
                db,
                "USUARIO@EXAMPLE.COM",
            )

        db.rollback()


def test_password_almacenada_como_hash(session_factory):
    with session_factory() as db:
        user = crear_usuario(db)

        assert user.password_hash != ("PruebaSegura123!")

        assert verify_password(
            "PruebaSegura123!",
            user.password_hash,
        )


def test_schema_no_expone_password(session_factory):
    with session_factory() as db:
        user = crear_usuario(db)

        result = UserSchema.model_validate(user).model_dump()

        assert "password" not in result
        assert "password_hash" not in result


def test_usuario_no_puede_asignarse_superuser():
    with pytest.raises(ValidationError):
        UserCreate(
            email="usuario@example.com",
            full_name="Usuario de prueba",
            password="PruebaSegura123!",
            is_superuser=True,
        )


def test_password_demasiado_corta():
    with pytest.raises(ValidationError):
        UserCreate(
            email="usuario@example.com",
            full_name="Usuario de prueba",
            password="123",
        )


def test_persistencia_usuario(session_factory):
    with session_factory() as db:
        user = crear_usuario(db)
        user_id = user.id

    with session_factory() as db:
        repository = UserRepository(db)

        result = repository.get_by_id(user_id)

        assert result is not None
        assert result.email == "usuario@example.com"
