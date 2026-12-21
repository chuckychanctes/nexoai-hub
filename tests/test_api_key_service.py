from datetime import UTC, datetime, timedelta

import pytest
from pydantic import ValidationError
from sqlalchemy import select

from backend.core.exceptions import NexoAIException
from backend.models.api_key import APIKey
from backend.models.project import Project
from backend.models.project_member import ProjectMember
from backend.models.user import User
from backend.schemas.api_key import APIKeyCreate
from backend.security.api_keys import verify_api_key
from backend.security.password import hash_password
from backend.security.roles import ProjectRole
from backend.security.scopes import APIKeyScope
from backend.services.api_key_service import APIKeyService


@pytest.fixture
def api_context(session_factory):
    with session_factory() as db:
        owner = User(
            email="owner@example.com",
            full_name="Propietario de prueba",
            password_hash=hash_password("PruebaSegura123!"),
            is_active=True,
            is_superuser=False,
        )

        outsider = User(
            email="outsider@example.com",
            full_name="Usuario externo",
            password_hash=hash_password("PruebaSegura123!"),
            is_active=True,
            is_superuser=False,
        )

        project = Project(
            name="Archivo Enigma",
            description="Proyecto de prueba",
            status="active",
        )

        other_project = Project(
            name="Bonsai Store",
            description="Otro proyecto",
            status="active",
        )

        db.add_all(
            [
                owner,
                outsider,
                project,
                other_project,
            ]
        )

        db.flush()

        membership = ProjectMember(
            user_id=owner.id,
            project_id=project.id,
            role=ProjectRole.OWNER.value,
        )

        db.add(membership)
        db.commit()

        yield {
            "db": db,
            "owner": owner,
            "outsider": outsider,
            "project": project,
            "other_project": other_project,
            "membership": membership,
            "service": APIKeyService(db),
        }


def create_key(context):
    return context["service"].create_api_key(
        context["project"].id,
        APIKeyCreate(
            name="n8n Archivo Enigma",
            scopes=[APIKeyScope.PROJECT_READ],
            expires_in_days=30,
        ),
        context["owner"],
    )


def test_crear_api_key(api_context):
    result = create_key(api_context)

    assert result.api_key.startswith("nxh_")
    assert result.is_active is True
    assert result.project_id == api_context["project"].id


def test_api_key_almacenada_como_hash(api_context):
    result = create_key(api_context)

    stored = api_context["db"].get(
        APIKey,
        result.id,
    )

    assert stored.key_hash != result.api_key

    assert verify_api_key(
        result.api_key,
        stored.key_hash,
    )


def test_listar_api_keys_sin_secretos(api_context):
    create_key(api_context)

    keys = api_context["service"].list_api_keys(
        api_context["project"].id,
        api_context["owner"],
    )

    assert len(keys) == 1

    data = keys[0].model_dump()

    assert "api_key" not in data
    assert "key_hash" not in data


def test_consultar_api_key(api_context):
    created = create_key(api_context)

    result = api_context["service"].get_api_key(
        api_context["project"].id,
        created.id,
        api_context["owner"],
    )

    assert result.id == created.id
    assert "api_key" not in result.model_dump()


def test_usuario_ajeno_no_crea_api_key(api_context):
    with pytest.raises(NexoAIException) as error:
        api_context["service"].create_api_key(
            api_context["project"].id,
            APIKeyCreate(
                name="Clave no autorizada",
                scopes=[APIKeyScope.PROJECT_READ],
            ),
            api_context["outsider"],
        )

    assert error.value.status_code == 404


def test_viewer_no_crea_api_key(api_context):
    api_context["membership"].role = ProjectRole.VIEWER.value

    api_context["db"].commit()

    with pytest.raises(NexoAIException) as error:
        create_key(api_context)

    assert error.value.status_code == 403


def test_autenticar_api_key(api_context):
    created = create_key(api_context)

    result = api_context["service"].authenticate_api_key(created.api_key)

    assert result.id == created.id


def test_api_key_invalida(api_context):
    with pytest.raises(NexoAIException) as error:
        api_context["service"].authenticate_api_key("clave-invalida")

    assert error.value.status_code == 401


def test_api_key_expirada(api_context):
    created = create_key(api_context)

    stored = api_context["db"].get(
        APIKey,
        created.id,
    )

    stored.expires_at = datetime.now(UTC) - timedelta(days=1)

    api_context["db"].commit()

    with pytest.raises(NexoAIException) as error:
        api_context["service"].authenticate_api_key(created.api_key)

    assert error.value.status_code == 401


def test_revocar_api_key(api_context):
    created = create_key(api_context)

    result = api_context["service"].revoke_api_key(
        api_context["project"].id,
        created.id,
        api_context["owner"],
    )

    assert result.is_active is False
    assert result.revoked_at is not None


def test_api_key_revocada_no_autentica(api_context):
    created = create_key(api_context)

    api_context["service"].revoke_api_key(
        api_context["project"].id,
        created.id,
        api_context["owner"],
    )

    with pytest.raises(NexoAIException) as error:
        api_context["service"].authenticate_api_key(created.api_key)

    assert error.value.status_code == 401


def test_api_key_proyecto_ajeno(api_context):
    created = create_key(api_context)

    with pytest.raises(NexoAIException) as error:
        api_context["service"].authorize_api_key(
            created.api_key,
            api_context["other_project"].id,
            APIKeyScope.PROJECT_READ,
        )

    assert error.value.status_code == 404


def test_api_key_scope_permitido(api_context):
    created = create_key(api_context)

    result = api_context["service"].authorize_api_key(
        created.api_key,
        api_context["project"].id,
        APIKeyScope.PROJECT_READ,
    )

    assert result.id == created.id


def test_api_key_scope_denegado(api_context):
    created = create_key(api_context)

    with pytest.raises(NexoAIException) as error:
        api_context["service"].authorize_api_key(
            created.api_key,
            api_context["project"].id,
            APIKeyScope.AUTOMATIONS_EXECUTE,
        )

    assert error.value.status_code == 403


def test_api_key_registra_ultimo_uso(api_context):
    created = create_key(api_context)

    assert created.last_used_at is None

    api_context["service"].authorize_api_key(
        created.api_key,
        api_context["project"].id,
        APIKeyScope.PROJECT_READ,
    )

    stored = api_context["db"].get(
        APIKey,
        created.id,
    )

    assert stored.last_used_at is not None


def test_api_key_creador_inactivo(api_context):
    created = create_key(api_context)

    api_context["owner"].is_active = False
    api_context["db"].commit()

    with pytest.raises(NexoAIException) as error:
        api_context["service"].authenticate_api_key(created.api_key)

    assert error.value.status_code == 401


def test_api_key_creador_sin_permisos(api_context):
    created = create_key(api_context)

    api_context["membership"].role = ProjectRole.VIEWER.value

    api_context["db"].commit()

    with pytest.raises(NexoAIException) as error:
        api_context["service"].authenticate_api_key(created.api_key)

    assert error.value.status_code == 401


def test_api_key_proyecto_inactivo(api_context):
    created = create_key(api_context)

    api_context["project"].status = "inactive"
    api_context["db"].commit()

    with pytest.raises(NexoAIException) as error:
        api_context["service"].authenticate_api_key(created.api_key)

    assert error.value.status_code == 401


def test_api_key_scopes_duplicados():
    with pytest.raises(ValidationError):
        APIKeyCreate(
            name="Clave de prueba",
            scopes=[
                APIKeyScope.PROJECT_READ,
                APIKeyScope.PROJECT_READ,
            ],
        )


def test_api_key_scope_invalido():
    with pytest.raises(ValidationError):
        APIKeyCreate(
            name="Clave de prueba",
            scopes=["admin:all"],
        )


def test_api_key_vencimiento_invalido():
    with pytest.raises(ValidationError):
        APIKeyCreate(
            name="Clave de prueba",
            scopes=[APIKeyScope.PROJECT_READ],
            expires_in_days=366,
        )


def test_api_key_revocada_conserva_registro(api_context):
    created = create_key(api_context)

    api_context["service"].revoke_api_key(
        api_context["project"].id,
        created.id,
        api_context["owner"],
    )

    keys = api_context["db"].scalars(select(APIKey)).all()

    assert len(keys) == 1
    assert keys[0].is_active is False
