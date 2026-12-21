from uuid import uuid4

import pytest
from sqlalchemy import inspect
from sqlalchemy.exc import IntegrityError

from backend.models.project import Project
from backend.models.project_member import ProjectMember
from backend.models.user import User
from backend.repositories.project_member_repository import (
    ProjectMemberRepository,
)
from backend.security.password import hash_password
from backend.security.roles import ProjectRole


def crear_datos(db):
    user = User(
        email="miembro@example.com",
        full_name="Miembro de prueba",
        password_hash=hash_password("PruebaSegura123!"),
    )

    project = Project(
        name="Proyecto de prueba",
        description="Prueba de membresias",
    )

    db.add_all([user, project])
    db.commit()

    return user, project


def test_tabla_project_members(test_engine):
    inspector = inspect(test_engine)

    assert "project_members" in (inspector.get_table_names())


def test_crear_membresia(session_factory):
    with session_factory() as db:
        user, project = crear_datos(db)

        repository = ProjectMemberRepository(db)

        member = ProjectMember(
            user_id=user.id,
            project_id=project.id,
            role=ProjectRole.OWNER.value,
        )

        repository.create(member)
        db.commit()

        assert member.id is not None
        assert member.role == "owner"


def test_buscar_membresia(session_factory):
    with session_factory() as db:
        user, project = crear_datos(db)

        repository = ProjectMemberRepository(db)

        repository.create(
            ProjectMember(
                user_id=user.id,
                project_id=project.id,
                role="viewer",
            )
        )

        db.commit()

        result = repository.get_membership(
            user.id,
            project.id,
        )

        assert result is not None
        assert result.role == "viewer"


def test_membresia_duplicada(session_factory):
    with session_factory() as db:
        user, project = crear_datos(db)

        repository = ProjectMemberRepository(db)

        repository.create(
            ProjectMember(
                user_id=user.id,
                project_id=project.id,
                role="viewer",
            )
        )

        db.commit()

        with pytest.raises(IntegrityError):
            repository.create(
                ProjectMember(
                    user_id=user.id,
                    project_id=project.id,
                    role="admin",
                )
            )

        db.rollback()


def test_rol_invalido(session_factory):
    with session_factory() as db:
        user, project = crear_datos(db)

        repository = ProjectMemberRepository(db)

        with pytest.raises(IntegrityError):
            repository.create(
                ProjectMember(
                    user_id=user.id,
                    project_id=project.id,
                    role="rol_inexistente",
                )
            )

        db.rollback()


def test_usuario_inexistente_en_membresia(
    session_factory,
):
    with session_factory() as db:
        _, project = crear_datos(db)

        repository = ProjectMemberRepository(db)

        with pytest.raises(IntegrityError):
            repository.create(
                ProjectMember(
                    user_id=uuid4(),
                    project_id=project.id,
                    role="viewer",
                )
            )

        db.rollback()


def test_proyecto_inexistente_en_membresia(
    session_factory,
):
    with session_factory() as db:
        user, _ = crear_datos(db)

        repository = ProjectMemberRepository(db)

        with pytest.raises(IntegrityError):
            repository.create(
                ProjectMember(
                    user_id=user.id,
                    project_id=uuid4(),
                    role="viewer",
                )
            )

        db.rollback()


def test_actualizar_rol(session_factory):
    with session_factory() as db:
        user, project = crear_datos(db)

        repository = ProjectMemberRepository(db)

        member = repository.create(
            ProjectMember(
                user_id=user.id,
                project_id=project.id,
                role="viewer",
            )
        )

        repository.update_role(
            member,
            ProjectRole.OPERATOR,
        )

        db.commit()

        assert member.role == "operator"


def test_eliminar_membresia(session_factory):
    with session_factory() as db:
        user, project = crear_datos(db)

        repository = ProjectMemberRepository(db)

        member = repository.create(
            ProjectMember(
                user_id=user.id,
                project_id=project.id,
                role="viewer",
            )
        )

        repository.delete(member)
        db.commit()

        assert (
            repository.get_membership(
                user.id,
                project.id,
            )
            is None
        )


def test_eliminar_proyecto_elimina_membresia(
    session_factory,
):
    with session_factory() as db:
        user, project = crear_datos(db)

        user_id = user.id
        project_id = project.id

        repository = ProjectMemberRepository(db)

        repository.create(
            ProjectMember(
                user_id=user_id,
                project_id=project_id,
                role="viewer",
            )
        )

        db.commit()

        db.delete(project)
        db.commit()

    with session_factory() as db:
        repository = ProjectMemberRepository(db)

        assert (
            repository.get_membership(
                user_id,
                project_id,
            )
            is None
        )
