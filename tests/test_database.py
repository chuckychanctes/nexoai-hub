from uuid import UUID

from sqlalchemy import inspect, select

from backend.models.project import Project
from backend.repositories.project_repository import (
    ProjectRepository,
)


def test_tabla_projects(test_engine):
    inspector = inspect(test_engine)

    assert "projects" in inspector.get_table_names()


def test_estado_database(client):
    response = client.get("/api/v1/system/database")

    assert response.status_code == 200

    data = response.json()["data"]

    assert data["status"] == "connected"
    assert data["engine"] == "sqlite"
    assert "projects" in data["tables"]


def test_persistencia_entre_sesiones(session_factory):
    with session_factory() as db:
        repository = ProjectRepository(db)

        project = repository.create(
            Project(
                name="Proyecto persistente",
                description="Prueba de persistencia",
                status="active",
            )
        )

        db.commit()

        project_id = project.id

    with session_factory() as db:
        repository = ProjectRepository(db)

        project = repository.get_by_id(project_id)

        assert project is not None
        assert project.name == "Proyecto persistente"


def test_api_guarda_en_database(
    client,
    session_factory,
):
    response = client.post(
        "/api/v1/projects",
        json={
            "name": "Proyecto API",
            "description": "Prueba de integracion",
        },
    )

    assert response.status_code == 201

    project_id = UUID(response.json()["data"]["id"])

    with session_factory() as db:
        project = db.get(
            Project,
            project_id,
        )

        assert project is not None
        assert project.name == "Proyecto API"


def test_eliminacion_en_database(
    client,
    session_factory,
):
    response = client.post(
        "/api/v1/projects",
        json={
            "name": "Proyecto para eliminar",
        },
    )

    assert response.status_code == 201

    project_id = response.json()["data"]["id"]

    response = client.delete(f"/api/v1/projects/{project_id}")

    assert response.status_code == 200

    with session_factory() as db:
        projects = db.scalars(select(Project)).all()

        assert len(projects) == 0


def test_database_no_preparada(
    client,
    test_engine,
):
    Project.__table__.drop(test_engine)

    response = client.get("/api/v1/system/database")

    assert response.status_code == 503

    assert response.json()["error"]["code"] == "DATABASE_NOT_READY"
