import pytest

from backend.models.api_key import APIKey
from backend.models.project import Project
from backend.models.project_member import ProjectMember
from backend.models.user import User


def test_database_todas_las_tablas(admin_client):
    response = admin_client.get("/api/v1/system/database")

    assert response.status_code == 200

    data = response.json()["data"]

    assert data["schema_ready"] is True

    assert set(data["required_tables"]) == {
        "users",
        "projects",
        "project_members",
        "api_keys",
    }

    assert set(data["required_tables"]).issubset(data["tables"])


@pytest.mark.parametrize(
    "model",
    [APIKey, ProjectMember],
)
def test_database_tabla_seguridad_faltante(
    admin_client,
    test_engine,
    model,
):
    model.__table__.drop(test_engine)

    response = admin_client.get("/api/v1/system/database")

    assert response.status_code == 503

    assert response.json()["error"]["code"] == "DATABASE_NOT_READY"


def test_database_tabla_projects_faltante(
    admin_client,
    test_engine,
):
    APIKey.__table__.drop(test_engine)
    ProjectMember.__table__.drop(test_engine)
    Project.__table__.drop(test_engine)

    response = admin_client.get("/api/v1/system/database")

    assert response.status_code == 503

    assert response.json()["error"]["code"] == "DATABASE_NOT_READY"


def test_database_tabla_users_faltante(
    session_factory,
    test_engine,
):
    from backend.core.exceptions import NexoAIException
    from backend.services.database_service import (
        get_database_status,
    )

    APIKey.__table__.drop(test_engine)
    ProjectMember.__table__.drop(test_engine)
    User.__table__.drop(test_engine)

    with session_factory() as db:
        with pytest.raises(NexoAIException) as error:
            get_database_status(db)

    assert error.value.status_code == 503
    assert error.value.code == "DATABASE_NOT_READY"
